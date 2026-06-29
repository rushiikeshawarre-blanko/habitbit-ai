import uuid
import httpx
import hashlib
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Header, HTTPException, Query, BackgroundTasks
from fastapi.responses import RedirectResponse
from app.core.config import settings
from app.services.supabase_client import SupabaseClient
from app.services.gmail_service import GmailService
from app.services.email_import_service import EmailImportService

router = APIRouter()
supabase_client = SupabaseClient()

def compute_content_hash(text: str) -> str:
    if not text:
        return ""
    normalized = "".join(text.split()).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

@router.get("/auth-url")
async def get_auth_url(x_user_email: str = Header(...)):
    """
    Enforces authentication, generates a random state UUID, stores it in the database,
    and returns the Google OAuth consent screen URL.
    """
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")

    # Generate a cryptographically random, short-lived state value
    state = str(uuid.uuid4())

    # Save state + user_id mapping to the database
    await supabase_client.create_oauth_state(state, user["id"])

    # Build Google OAuth consent screen URL requesting readonly gmail access
    redirect_uri = f"{settings.BACKEND_URL.rstrip('/')}/api/gmail/callback"
    
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Generating OAuth URL - BACKEND_URL: {settings.BACKEND_URL}, FRONTEND_URL: {settings.FRONTEND_URL}, redirect_uri: {redirect_uri}")

    google_url = (
        "https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={settings.GOOGLE_CLIENT_ID}&"
        f"redirect_uri={redirect_uri}&"
        "response_type=code&"
        "scope=openid%20email%20https://www.googleapis.com/auth/gmail.readonly&"
        "access_type=offline&"
        "prompt=consent&"
        f"state={state}"
    )

    return {"url": google_url}

@router.get("/callback")
async def oauth_callback(
    code: str = Query(None),
    state: str = Query(None),
    error: str = Query(None)
):
    """
    Receives code and state from Google. Validates the state against the database,
    exchanges the code for OAuth tokens, verifies Gmail email address consistency,
    persists the refresh token, and redirects back to the dashboard.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    frontend_base = settings.FRONTEND_URL.rstrip('/')
    backend_base = settings.BACKEND_URL.rstrip('/')
    
    logger.info(f"OAuth Callback Init - FRONTEND_URL: {settings.FRONTEND_URL}, BACKEND_URL: {settings.BACKEND_URL}")

    if error:
        logger.info(f"OAuth Callback Error redirect: {frontend_base}/dashboard?gmail=error&message={error}")
        return RedirectResponse(url=f"{frontend_base}/dashboard?gmail=error&message={error}")

    if not code or not state:
        logger.info(f"OAuth Callback Missing Parameters redirect: {frontend_base}/dashboard?gmail=error&message=missing_parameters")
        return RedirectResponse(url=f"{frontend_base}/dashboard?gmail=error&message=missing_parameters")

    # 1. Validate state and retrieve user_id. Deleted immediately on read inside the helper.
    state_record = await supabase_client.get_and_delete_oauth_state(state)
    if not state_record:
        logger.info(f"OAuth Callback Invalid State redirect: {frontend_base}/dashboard?gmail=error&message=invalid_state")
        return RedirectResponse(url=f"{frontend_base}/dashboard?gmail=error&message=invalid_state")

    user_id = state_record["user_id"]

    try:
        # 2. Exchange authorization code for tokens
        redirect_uri = f"{backend_base}/api/gmail/callback"
        logger.info(f"OAuth Code Exchange redirect_uri used: {redirect_uri}")
        
        async with httpx.AsyncClient() as client:
            token_resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "code": code,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code"
                }
            )
            
            if token_resp.status_code != 200:
                logger.info(f"OAuth Token Exchange Failed redirect: {frontend_base}/dashboard?gmail=error&message=token_exchange_failed")
                return RedirectResponse(url=f"{frontend_base}/dashboard?gmail=error&message=token_exchange_failed")
            
            token_data = token_resp.json()
            access_token = token_data.get("access_token")
            refresh_token = token_data.get("refresh_token")
            expires_in = token_data.get("expires_in", 3600)

            # Google only returns refresh_token on the first select or if prompt=consent.
            # Fall back to existing one if we don't receive a new one.
            if not refresh_token:
                existing = await supabase_client.get_gmail_token_by_user_id(user_id)
                if existing and existing.get("refresh_token"):
                    refresh_token = existing["refresh_token"]
                else:
                    logger.info(f"OAuth Missing Refresh Token redirect: {frontend_base}/dashboard?gmail=error&message=missing_refresh_token")
                    return RedirectResponse(url=f"{frontend_base}/dashboard?gmail=error&message=missing_refresh_token")

        # 3. Retrieve Gmail email address from Google profile to verify consistency
        async with httpx.AsyncClient() as client:
            profile_resp = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"}
            )

            if profile_resp.status_code != 200:
                logger.info(f"OAuth Profile Retrieval Failed redirect: {frontend_base}/dashboard?gmail=error&message=failed_to_fetch_profile")
                return RedirectResponse(url=f"{frontend_base}/dashboard?gmail=error&message=failed_to_fetch_profile")
            
            google_email = profile_resp.json().get("email")

        # Calculate expiration time
        expires_at = (datetime.now(timezone.utc) + timedelta(seconds=expires_in)).isoformat()

        # 4. Save/update refresh token in database (Access tokens are NOT persisted long term)
        await supabase_client.save_gmail_token(
            user_id=user_id,
            google_email=google_email,
            refresh_token=refresh_token,
            expires_at=expires_at,
            gmail_connected=True
        )

        # 5. Consistency check with user email
        user_record = await supabase_client.get_user_by_id(user_id)
        user_email = user_record.get("email", "")

        if google_email.lower() != user_email.lower():
            # Mismatch warning redirect (do not block user, but show warning)
            logger.info(f"OAuth Email Mismatch redirect: {frontend_base}/dashboard?gmail=mismatch&gmail_email={google_email}")
            return RedirectResponse(url=f"{frontend_base}/dashboard?gmail=mismatch&gmail_email={google_email}")
        
        logger.info(f"OAuth Success redirect: {frontend_base}/dashboard?gmail=connected")
        return RedirectResponse(url=f"{frontend_base}/dashboard?gmail=connected")

    except Exception as e:
        logger.info(f"OAuth Exception redirect: {frontend_base}/dashboard?gmail=error&message={str(e)}")
        return RedirectResponse(url=f"{frontend_base}/dashboard?gmail=error&message={str(e)}")

@router.get("/status")
async def get_gmail_status(x_user_email: str = Header(...)):
    """
    Returns the Gmail connection status of the user.
    Status is based on the gmail_connected flag and token validity.
    """
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")

    token_info = await supabase_client.get_gmail_token_by_user_id(user["id"])
    if not token_info:
        return {"connected": False}

    # Verify connection flag is true
    if not token_info.get("gmail_connected", False):
        return {"connected": False}

    # Verify refresh token exists and is valid
    refresh_token = token_info.get("refresh_token")
    if not refresh_token:
        return {"connected": False}

    is_valid = await GmailService.validate_token(refresh_token)
    if not is_valid:
        return {"connected": False}

    return {"connected": True}

@router.post("/disconnect")
async def disconnect_gmail(x_user_email: str = Header(...)):
    """
    Disconnects the Gmail account for the authenticated user by setting gmail_connected = False.
    """
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")

    await supabase_client.disconnect_gmail(user["id"])
    return {"connected": False}

@router.get("/test")
async def test_gmail_api(x_user_email: str = Header(...)):
    """
    Temporary endpoint to verify refresh token -> access token -> Gmail API flow.
    """
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")
    
    token_info = await supabase_client.get_gmail_token_by_user_id(user["id"])
    if not token_info or not token_info.get("refresh_token"):
        raise HTTPException(status_code=400, detail="Gmail not connected for this user.")
    
    refresh_token = token_info["refresh_token"]
    try:
        token_data = await GmailService.refresh_access_token(refresh_token)
        access_token = token_data.get("access_token")
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://gmail.googleapis.com/gmail/v1/users/me/profile",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            if resp.status_code != 200:
                raise Exception(f"Failed to fetch Gmail profile: {resp.text}")
            profile = resp.json()
            return {
                "success": True,
                "email": profile.get("emailAddress"),
                "gmail_api_working": True
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/test-messages")
async def test_gmail_messages(x_user_email: str = Header(...)):
    """
    Temporary endpoint to retrieve the latest 5 message IDs and thread IDs.
    """
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")
    
    token_info = await supabase_client.get_gmail_token_by_user_id(user["id"])
    if not token_info or not token_info.get("refresh_token"):
        raise HTTPException(status_code=400, detail="Gmail not connected for this user.")
    
    refresh_token = token_info["refresh_token"]
    try:
        token_data = await GmailService.refresh_access_token(refresh_token)
        access_token = token_data.get("access_token")
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://gmail.googleapis.com/gmail/v1/users/me/messages",
                headers={"Authorization": f"Bearer {access_token}"},
                params={"maxResults": 5}
            )
            if resp.status_code != 200:
                raise Exception(f"Failed to fetch Gmail messages: {resp.text}")
            data = resp.json()
            messages = data.get("messages", [])
            return [{"id": msg.get("id"), "threadId": msg.get("threadId")} for msg in messages]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

active_ingestion_users = set()

async def run_full_ingestion_pipeline(user_id: str, user_email: str):
    """
    Orchestrates the entire ingestion pipeline:
    1. Import emails (metadata) from Gmail.
    2. Fetch HTML bodies for unfetched emails.
    3. Parse email bodies and save orders + order items.
    4. Run food classification and health scoring.
    """
    import logging
    from datetime import datetime, timezone
    from app.services.supabase_client import SupabaseClient
    from app.services.email_import_service import EmailImportService
    from app.services.gmail_service import GmailService
    from app.services.order_parser_service import OrderParserService
    from app.services.idempotency_utils import (
        is_payload_identical,
        compute_order_fingerprint,
        compute_content_hash
    )

    logger = logging.getLogger(__name__)

    if user_id in active_ingestion_users:
        logger.info(f"Ingestion pipeline already running for user: {user_email}. Skipping duplicate request.")
        return

    active_ingestion_users.add(user_id)
    logger.info(f"Starting full background ingestion pipeline for user: {user_email}")

    supabase_client = SupabaseClient()

    try:
        # Step 1: Import email metadata
        logger.info("Ingestion Step 1/4: Discovering order emails...")
        await EmailImportService.import_all_order_emails(user_id)

        # Step 2: Fetch HTML bodies
        logger.info("Ingestion Step 2/4: Caching email bodies...")
        token_info = await supabase_client.get_gmail_token_by_user_id(user_id)
        if not token_info or not token_info.get("refresh_token") or not token_info.get("gmail_connected"):
            logger.warning(f"Gmail not connected or refresh token missing for user {user_id}")
            return

        try:
            token_data = await GmailService.refresh_access_token(token_info["refresh_token"])
            access_token = token_data.get("access_token")
        except Exception as e:
            logger.error(f"Failed to refresh access token: {str(e)}")
            return

        unfetched_emails = await supabase_client.get_unfetched_order_emails(user_id)
        for email in unfetched_emails:
            msg_id = email["gmail_message_id"]
            try:
                full_msg = await GmailService.get_full_message(access_token, msg_id)
                html = full_msg.get("html_body", "")
                text = full_msg.get("text_body", "")
                body_for_hash = text or html
                content_hash = compute_content_hash(body_for_hash)

                existing = await supabase_client.get_email_by_content_hash(user_id, content_hash)
                if existing and existing[0]["gmail_message_id"] != msg_id:
                    await supabase_client.update_order_email_duplicate(msg_id, content_hash)
                    continue

                await supabase_client.update_order_email_body(msg_id, html, text, content_hash)
            except Exception as e:
                logger.error(f"Failed to fetch body for message {msg_id}: {e}")

        # Step 3: Parse emails into orders
        logger.info("Ingestion Step 3/4: Parsing restaurant orders...")
        fetched_emails = await supabase_client.get_fetched_order_emails(user_id)
        existing_orders = await supabase_client.get_orders(user_id)
        existing_msg_ids = {o["gmail_message_id"] for o in existing_orders if o.get("gmail_message_id")}

        existing_order_map = {}
        for o in existing_orders:
            if o.get("platform") and o.get("order_number"):
                key = (
                    user_id,
                    o["platform"].capitalize(),
                    str(o["order_number"]).strip().lower()
                )
                existing_order_map[key] = o

        existing_fingerprints = {compute_order_fingerprint(o) for o in existing_orders}
        parser_service = OrderParserService()
        seen_in_batch = set()
        success_count = 0

        for email in fetched_emails:
            msg_id = email["gmail_message_id"]
            platform = email["source"]
            html_body = email.get("html_body", "")
            received_at = email.get("received_at")

            if msg_id in existing_msg_ids:
                continue

            if not received_at:
                received_at = datetime.now(timezone.utc).isoformat()
            elif isinstance(received_at, datetime):
                received_at = received_at.isoformat()

            res = parser_service.parse_email_content(platform, html_body, received_at)
            order_num = res.get("order_number")

            if res["parsed"] and order_num:
                order_num_str = str(order_num).strip().lower()
                plat_cap = platform.capitalize()
                order_key = (user_id, plat_cap, order_num_str)

                if order_key in seen_in_batch:
                    continue
                seen_in_batch.add(order_key)

                if order_key in existing_order_map:
                    old_order = existing_order_map[order_key]
                    new_payload = {
                        "restaurant_name": res.get("restaurant_name"),
                        "ordered_at": res.get("ordered_at") or received_at,
                        "total_amount": res.get("total_amount"),
                        "items": res.get("items") or []
                    }
                    if is_payload_identical(old_order, new_payload):
                        continue
                    else:
                        continue

            elif res["parsed"] and not order_num:
                fingerprint_payload = {
                    "user_id": user_id,
                    "platform": platform.capitalize(),
                    "restaurant_name": res.get("restaurant_name"),
                    "ordered_at": res.get("ordered_at") or received_at,
                    "total_amount": res.get("total_amount"),
                    "items": res.get("items") or []
                }
                new_fp = compute_order_fingerprint(fingerprint_payload)

                if new_fp in seen_in_batch:
                    continue
                seen_in_batch.add(new_fp)

                if new_fp in existing_fingerprints:
                    continue
                existing_fingerprints.add(new_fp)

            order_payload = {
                "user_id": user_id,
                "gmail_message_id": msg_id,
                "platform": platform.capitalize(),
                "restaurant_name": res.get("restaurant_name"),
                "order_number": res.get("order_number"),
                "ordered_at": res.get("ordered_at") or received_at,
                "subtotal": res.get("subtotal"),
                "taxes": res.get("taxes"),
                "delivery_fee": res.get("delivery_fee"),
                "discount": res.get("discount"),
                "total_amount": res.get("total_amount"),
                "currency": "INR",
                "parsed": res["parsed"],
                "parsed_at": res.get("parsed_at"),
                "parse_error": res.get("parse_error"),
                "parser_version": res.get("parser_version") or "v1"
            }

            try:
                saved_order = await supabase_client.save_order(order_payload)
                if res["parsed"] and saved_order and "id" in saved_order:
                    await supabase_client.save_order_items(
                        saved_order["id"],
                        [{"item_name": item["name"], "quantity": item["quantity"], "item_price": item.get("price")} for item in res["items"]]
                    )
                    success_count += 1
            except Exception as e:
                logger.error(f"Failed to save order/items for message {msg_id}: {e}")

        # Step 4: Run food classification pipeline
        logger.info("Ingestion Step 4/4: Triggering food classification pipeline...")
        await run_user_classification_pipeline(user_id, user_email)
        logger.info("Background ingestion and analysis pipeline finished successfully.")

    except Exception as e:
        logger.error(f"Failed during full ingestion pipeline: {e}", exc_info=True)
    finally:
        active_ingestion_users.discard(user_id)

@router.post("/import-orders")
async def import_orders(
    background_tasks: BackgroundTasks,
    x_user_email: str = Header(...)
):
    """
    Import Swiggy and Zomato order emails from Gmail and save them to Supabase.
    Orchestrates the full ingestion process asynchronously.
    """
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")
        
    # Start the full ingestion and analysis pipeline asynchronously
    background_tasks.add_task(run_full_ingestion_pipeline, user["id"], user["email"])
    
    return {
        "status": "started",
        "message": "Background ingestion started"
    }

@router.get("/order-emails")
async def list_order_emails(x_user_email: str = Header(...)):
    """
    Returns stored order emails for the current user.
    """
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")
        
    try:
        emails = await supabase_client.get_order_emails(user["id"])
        return emails
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/fetch-order-bodies")
async def fetch_order_bodies(x_user_email: str = Header(...)):
    """
    Download HTML/Text bodies from Gmail for all ORDER_RESTAURANT emails 
    that haven't been fetched yet.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")
        
    token_info = await supabase_client.get_gmail_token_by_user_id(user["id"])
    if not token_info or not token_info.get("refresh_token") or not token_info.get("gmail_connected"):
        raise HTTPException(status_code=400, detail="Gmail not connected for this user.")
        
    # Refresh access token
    try:
        token_data = await GmailService.refresh_access_token(token_info["refresh_token"])
        access_token = token_data.get("access_token")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to refresh access token: {str(e)}")
        
    # Get all unfetched order emails
    unfetched_emails = await supabase_client.get_unfetched_order_emails(user["id"])
    
    fetched_count = 0
    skipped_dup_msg = 0
    for email in unfetched_emails:
        msg_id = email["gmail_message_id"]
        try:
            full_msg = await GmailService.get_full_message(access_token, msg_id)
            html = full_msg.get("html_body", "")
            text = full_msg.get("text_body", "")
            
            body_for_hash = text or html
            content_hash = compute_content_hash(body_for_hash)
            
            # Check for content hash duplicates
            existing = await supabase_client.get_email_by_content_hash(user["id"], content_hash)
            if existing and existing[0]["gmail_message_id"] != msg_id:
                await supabase_client.update_order_email_duplicate(msg_id, content_hash)
                skipped_dup_msg += 1
                logger.info(f"✓ Skipped Duplicate Gmail Message: {msg_id}")
                continue
                
            await supabase_client.update_order_email_body(
                msg_id,
                html,
                text,
                content_hash
            )
            fetched_count += 1
        except Exception as e:
            logger.error(f"Failed to fetch body for message {msg_id}: {e}")
            
    return {
        "emails_processed": len(unfetched_emails),
        "bodies_fetched": fetched_count,
        "skipped_duplicates": skipped_dup_msg
    }

# In-memory lock set to prevent concurrent classifications for the same user
active_classification_users = set()

async def run_user_classification_pipeline(user_id: str, user_email: str):
    """
    Runs the complete food classification and health scoring pipeline for the user's dishes.
    Called automatically after a successful Gmail import/parsing run.
    """
    import logging
    from datetime import datetime, timezone
    from app.services.supabase_client import SupabaseClient
    from app.services.food_classifier_service import FoodClassifierService
    from app.services.food_normalizer import normalize_food_name
    from app.services.health_rule_engine import HealthRuleEngine
    from app.core.health_rules import HealthRulesConfig

    logger = logging.getLogger(__name__)

    if user_id in active_classification_users:
        logger.info(f"Classification pipeline already running for user: {user_email}. Skipping duplicate request.")
        return

    active_classification_users.add(user_id)
    logger.info(f"Starting automatic classification pipeline for user: {user_email}")
    
    supabase_client = SupabaseClient()
    
    try:
        # 1. Fetch user orders
        orders = await supabase_client.get_orders(user_id)
        if not orders:
            logger.info("No orders found for classification.")
            return

        # 2. Extract unique raw food names
        raw_food_names = []
        for order in orders:
            for item in order.get("order_items", []):
                name = item.get("item_name")
                if name:
                    raw_food_names.append(name)
                    
        if not raw_food_names:
            logger.info("No order items found to classify.")
            return

        # 3. Step 1: Classify raw food names using AI and cache them
        classifier_service = FoodClassifierService(supabase_client=supabase_client)
        classification_result = await classifier_service.classify_foods(raw_food_names)
        logger.info(f"AI Food Classification complete: {classification_result.get('metrics')}")

        # 4. Step 2: Extract normalized names for health scoring
        normalized_names = set()
        for name in raw_food_names:
            norm = normalize_food_name(name)
            if norm:
                normalized_names.add(norm)
                
        unique_names_list = list(normalized_names)
        if not unique_names_list:
            logger.info("No normalized names found for health scoring.")
            return

        # 5. Step 3: Run the Health Scoring Engine on all unique foods
        cached_classifications = await supabase_client.get_food_classifications_batch(unique_names_list)
        health_engine = HealthRuleEngine()
        current_rule_ver = HealthRulesConfig.get_rule_version()
        current_enrichment_ver = health_engine.knowledge_resolver.enrichment_version
        
        records_to_save = []
        
        for norm_name in unique_names_list:
            record = cached_classifications.get(norm_name)
            if not record or record.get("status") != "Completed":
                continue
                
            has_valid_health = (
                record.get("health_category") is not None and
                record.get("rule_version") == current_rule_ver and
                record.get("enrichment_version") == current_enrichment_ver
            )
            
            if not has_valid_health:
                health_output = health_engine.evaluate_health(record)
                updated_record = record.copy()
                updated_record.update({
                    "health_category": health_output["health_category"].value if hasattr(health_output["health_category"], "value") else str(health_output["health_category"]),
                    "health_score": health_output["health_score"],
                    "health_reason": health_output["health_reason"],
                    "positive_factors": health_output["positive_factors"],
                    "negative_factors": health_output["negative_factors"],
                    "rule_version": health_output["rule_version"],
                    "scoring_version": health_output["scoring_version"],
                    
                    # Knowledge fields
                    "food_group": health_output["food_group"],
                    "glycemic_load": health_output["glycemic_load"],
                    "fat_quality": health_output["fat_quality"],
                    "fruit_vegetable_percentage": health_output["fruit_vegetable_percentage"],
                    "beverage_type": health_output["beverage_type"],
                    "nova_group": health_output["nova_group"],
                    "enrichment_version": health_output["enrichment_version"],
                    "enriched_at": datetime.now(timezone.utc).isoformat(),
                    "health_classified_at": datetime.now(timezone.utc).isoformat(),
                    
                    # Principal resolver fields
                    "knowledge_source": health_output["knowledge_source"],
                    "knowledge_confidence": health_output["knowledge_confidence"],
                    "dietary_tags": health_output["dietary_tags"],
                    "primary_ingredient": health_output["primary_ingredient"],
                    "secondary_ingredients": health_output["secondary_ingredients"],
                    "cuisine": health_output["cuisine"],
                    "meal_type": health_output["meal_type"]
                })
                records_to_save.append(updated_record)

        if records_to_save:
            await supabase_client.save_food_classifications_bulk(records_to_save)
            logger.info(f"Successfully computed and saved {len(records_to_save)} health classifications.")
        else:
            logger.info("All imported food items already had cached health scores.")

    except Exception as e:
        logger.error(f"Failed during user classification pipeline: {e}", exc_info=True)
    finally:
        active_classification_users.discard(user_id)

@router.post("/parse-orders")
async def parse_orders(
    background_tasks: BackgroundTasks,
    x_user_email: str = Header(...)
):
    """
    Parse previously downloaded HTML emails and store structured orders & order_items.
    Does not make any Gmail API calls.
    """
    import logging
    logger = logging.getLogger(__name__)
    
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")
        
    fetched_emails = await supabase_client.get_fetched_order_emails(user["id"])
    
    # 1. Fetch all existing user orders to construct the lookup indexes
    existing_orders = await supabase_client.get_orders(user["id"])
    existing_msg_ids = {o["gmail_message_id"] for o in existing_orders if o.get("gmail_message_id")}
    
    # Map key (user_id, platform, order_number) to existing order records
    existing_order_map = {}
    for o in existing_orders:
        if o.get("platform") and o.get("order_number"):
            key = (
                user["id"],
                o["platform"].capitalize(),
                str(o["order_number"]).strip().lower()
            )
            existing_order_map[key] = o

    from app.services.idempotency_utils import (
        is_payload_identical,
        compute_order_fingerprint,
        compute_content_hash
    )
    
    # Compute fingerprints for all existing database orders
    existing_fingerprints = {compute_order_fingerprint(o) for o in existing_orders}
    
    from app.services.order_parser_service import OrderParserService
    parser_service = OrderParserService()
    
    success_count = 0
    fail_count = 0
    skipped_dup_batch = 0
    skipped_dup_db = 0
    
    # 2. In-memory set of seen keys in this batch: can be (user_id, platform, order_number) or fingerprint
    seen_in_batch = set()
    
    for email in fetched_emails:
        msg_id = email["gmail_message_id"]
        platform = email["source"] # "swiggy" or "zomato"
        html_body = email.get("html_body", "")
        received_at = email.get("received_at")
        
        # 3. Skip parsing completely if this message ID was already parsed and stored (Rule 4)
        if msg_id in existing_msg_ids:
            skipped_dup_db += 1
            logger.info(f"✓ Skipped Duplicate Gmail Message (by message ID): {msg_id}")
            continue
            
        # Format date for output
        if not received_at:
            received_at = datetime.now(timezone.utc).isoformat()
        elif isinstance(received_at, datetime):
            received_at = received_at.isoformat()
            
        # Parse content
        res = parser_service.parse_email_content(platform, html_body, received_at)
        
        # Verify if parsed successfully and check constraints
        order_num = res.get("order_number")
        
        # Layer 2 check: Deduplicate using unique platform + order number (Rule 1, 2, 3)
        if res["parsed"] and order_num:
            order_num_str = str(order_num).strip().lower()
            plat_cap = platform.capitalize()
            order_key = (user["id"], plat_cap, order_num_str)
            
            # Check in-memory batch set
            if order_key in seen_in_batch:
                skipped_dup_batch += 1
                logger.info(f"✓ Skipped Duplicate Order In Batch: {order_num}")
                continue
            seen_in_batch.add(order_key)
            
            # Check database records
            if order_key in existing_order_map:
                old_order = existing_order_map[order_key]
                new_payload = {
                    "restaurant_name": res.get("restaurant_name"),
                    "ordered_at": res.get("ordered_at") or received_at,
                    "total_amount": res.get("total_amount"),
                    "items": res.get("items") or []
                }
                
                if is_payload_identical(old_order, new_payload):
                    # Rule 2: Identical payload - treat as identical duplicate. Skip.
                    skipped_dup_db += 1
                    logger.info(f"✓ Skipped Identical Duplicate Order (already in DB): {order_num}")
                    continue
                else:
                    # Rule 3: Conflicting payload - warn and skip. Do NOT overwrite.
                    skipped_dup_db += 1
                    logger.warning(
                        f"⚠ CONFLICT DETECTED for Order {order_num}: "
                        f"Database payload differs from current email payload. Keep database record unchanged. "
                        f"Old Restaurant: '{old_order.get('restaurant_name')}', "
                        f"New Restaurant: '{res.get('restaurant_name')}'"
                    )
                    continue
                    
        # Check fallback fingerprint if order number is missing (Rule 6)
        elif res["parsed"] and not order_num:
            fingerprint_payload = {
                "user_id": user["id"],
                "platform": platform.capitalize(),
                "restaurant_name": res.get("restaurant_name"),
                "ordered_at": res.get("ordered_at") or received_at,
                "total_amount": res.get("total_amount"),
                "items": res.get("items") or []
            }
            new_fp = compute_order_fingerprint(fingerprint_payload)
            
            # Check seen in batch
            if new_fp in seen_in_batch:
                skipped_dup_batch += 1
                logger.info("✓ Skipped Duplicate Fingerprint In Batch")
                continue
            seen_in_batch.add(new_fp)
            
            # Check database fingerprints
            if new_fp in existing_fingerprints:
                skipped_dup_db += 1
                logger.info("✓ Skipped Duplicate Order (matching fallback fingerprint)")
                continue
                
            existing_fingerprints.add(new_fp)
            
        # Build order payload
        order_payload = {
            "user_id": user["id"],
            "gmail_message_id": msg_id,
            "platform": platform.capitalize(),
            "restaurant_name": res.get("restaurant_name"),
            "order_number": res.get("order_number"),
            "ordered_at": res.get("ordered_at") or received_at,
            "subtotal": res.get("subtotal"),
            "taxes": res.get("taxes"),
            "delivery_fee": res.get("delivery_fee"),
            "discount": res.get("discount"),
            "total_amount": res.get("total_amount"),
            "currency": "INR",
            "parsed": res["parsed"],
            "parsed_at": res.get("parsed_at"),
            "parse_error": res.get("parse_error"),
            "parser_version": res.get("parser_version") or "v1"
        }
        
        try:
            # Save order record (UPSERT)
            saved_order = await supabase_client.save_order(order_payload)
            
            if res["parsed"] and saved_order and "id" in saved_order:
                # Save items nested
                await supabase_client.save_order_items(
                    saved_order["id"],
                    [{"item_name": item["name"], "quantity": item["quantity"], "item_price": item.get("price")} for item in res["items"]]
                )
                success_count += 1
                logger.info(f"✓ Imported Order {res.get('order_number')}")
            else:
                fail_count += 1
        except Exception as e:
            logger.error(f"Failed to save order/items for message {msg_id}: {e}", exc_info=True)
            fail_count += 1
            
    if success_count > 0:
        background_tasks.add_task(run_user_classification_pipeline, user["id"], user["email"])

    return {
        "emails_processed": len(fetched_emails),
        "orders_parsed": success_count,
        "failed": fail_count,
        "skipped_duplicate_batch": skipped_dup_batch,
        "skipped_duplicate_db": skipped_dup_db
    }

