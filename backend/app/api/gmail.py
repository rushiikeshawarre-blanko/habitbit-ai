import uuid
import httpx
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import RedirectResponse
from app.core.config import settings
from app.services.supabase_client import SupabaseClient
from app.services.gmail_service import GmailService
from app.services.email_import_service import EmailImportService

router = APIRouter()
supabase_client = SupabaseClient()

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
    redirect_uri = "http://localhost:8000/api/gmail/callback"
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
    if error:
        return RedirectResponse(url=f"http://localhost:3000/dashboard?gmail=error&message={error}")

    if not code or not state:
        return RedirectResponse(url="http://localhost:3000/dashboard?gmail=error&message=missing_parameters")

    # 1. Validate state and retrieve user_id. Deleted immediately on read inside the helper.
    state_record = await supabase_client.get_and_delete_oauth_state(state)
    if not state_record:
        return RedirectResponse(url="http://localhost:3000/dashboard?gmail=error&message=invalid_state")

    user_id = state_record["user_id"]

    try:
        # 2. Exchange authorization code for tokens
        redirect_uri = "http://localhost:8000/api/gmail/callback"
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
                return RedirectResponse(url="http://localhost:3000/dashboard?gmail=error&message=token_exchange_failed")
            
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
                    return RedirectResponse(url="http://localhost:3000/dashboard?gmail=error&message=missing_refresh_token")

        # 3. Retrieve Gmail email address from Google profile to verify consistency
        async with httpx.AsyncClient() as client:
            profile_resp = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"}
            )

            if profile_resp.status_code != 200:
                return RedirectResponse(url="http://localhost:3000/dashboard?gmail=error&message=failed_to_fetch_profile")
            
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
            return RedirectResponse(url=f"http://localhost:3000/dashboard?gmail=mismatch&gmail_email={google_email}")
        
        return RedirectResponse(url="http://localhost:3000/dashboard?gmail=connected")

    except Exception as e:
        return RedirectResponse(url=f"http://localhost:3000/dashboard?gmail=error&message={str(e)}")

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
