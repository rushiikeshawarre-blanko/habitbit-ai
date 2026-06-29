import uuid
import httpx
import hashlib
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Header, HTTPException, Query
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

@router.post("/import-orders")
async def import_orders(x_user_email: str = Header(...)):
    """
    Import Swiggy and Zomato order emails from Gmail and save them to Supabase.
    """
    user = await supabase_client.get_user_by_email(x_user_email)
    if not user:
        raise HTTPException(status_code=401, detail="User not authenticated.")
        
    try:
        stats = await EmailImportService.import_all_order_emails(user["id"])
        return {
            "success": True,
            **stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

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

@router.post("/parse-orders")
async def parse_orders(x_user_email: str = Header(...)):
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
            
    return {
        "emails_processed": len(fetched_emails),
        "orders_parsed": success_count,
        "failed": fail_count,
        "skipped_duplicate_batch": skipped_dup_batch,
        "skipped_duplicate_db": skipped_dup_db
    }

