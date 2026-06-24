import httpx
from datetime import datetime, timezone
from app.core.config import settings

class SupabaseClient:
    def __init__(self):
        self.url = settings.SUPABASE_URL.rstrip('/')
        self.headers = {
            "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
            "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
            "Content-Type": "application/json"
        }

    async def get_user_by_email(self, email: str) -> dict:
        """
        Retrieve a user record from Supabase by their email address.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/users?email=eq.{email}",
                headers=self.headers
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    users = resp.json()
                    return users[0] if users else None
                except Exception:
                    pass
            return None

    async def get_user_by_id(self, user_id: str) -> dict:
        """
        Retrieve a user record from Supabase by their UUID.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/users?id=eq.{user_id}",
                headers=self.headers
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    users = resp.json()
                    return users[0] if users else None
                except Exception:
                    pass
            return None

    async def get_gmail_token_by_user_id(self, user_id: str) -> dict:
        """
        Retrieve the Gmail token record for a user.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/gmail_tokens?user_id=eq.{user_id}",
                headers=self.headers
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    tokens = resp.json()
                    return tokens[0] if tokens else None
                except Exception:
                    pass
            return None

    async def save_gmail_token(self, user_id: str, google_email: str, refresh_token: str, expires_at: str = None, gmail_connected: bool = True):
        """
        Create or update the user's Gmail token record.
        """
        existing = await self.get_gmail_token_by_user_id(user_id)
        
        # Build payload with utcnow updated_at timestamp
        utcnow_str = datetime.now(timezone.utc).isoformat()
        payload = {
            "google_email": google_email,
            "refresh_token": refresh_token,
            "expires_at": expires_at,
            "gmail_connected": gmail_connected,
            "updated_at": utcnow_str
        }
        
        headers = self.headers.copy()
        headers["Prefer"] = "return=representation"
        
        async with httpx.AsyncClient() as client:
            if existing:
                resp = await client.patch(
                    f"{self.url}/rest/v1/gmail_tokens?user_id=eq.{user_id}",
                    headers=headers,
                    json=payload
                )
            else:
                payload["user_id"] = user_id
                payload["created_at"] = utcnow_str
                resp = await client.post(
                    f"{self.url}/rest/v1/gmail_tokens",
                    headers=headers,
                    json=payload
                )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    return resp.json()
                except Exception:
                    pass
            return {"success": True}

    async def disconnect_gmail(self, user_id: str):
        """
        Disconnect Gmail by setting gmail_connected to False in the database.
        """
        utcnow_str = datetime.now(timezone.utc).isoformat()
        headers = self.headers.copy()
        headers["Prefer"] = "return=representation"
        async with httpx.AsyncClient() as client:
            resp = await client.patch(
                f"{self.url}/rest/v1/gmail_tokens?user_id=eq.{user_id}",
                headers=headers,
                json={
                    "gmail_connected": False,
                    "updated_at": utcnow_str
                }
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    return resp.json()
                except Exception:
                    pass
            return {"success": True}

    async def create_oauth_state(self, state: str, user_id: str):
        """
        Store a transient OAuth state token mapped to a specific user.
        Cleans up any older states for this user first.
        """
        utcnow_str = datetime.now(timezone.utc).isoformat()
        async with httpx.AsyncClient() as client:
            # Clean up existing state rows for this user
            await client.delete(
                f"{self.url}/rest/v1/gmail_oauth_states?user_id=eq.{user_id}",
                headers=self.headers
            )
            
            headers = self.headers.copy()
            headers["Prefer"] = "return=representation"
            resp = await client.post(
                f"{self.url}/rest/v1/gmail_oauth_states",
                headers=headers,
                json={
                    "state": state,
                    "user_id": user_id,
                    "created_at": utcnow_str
                }
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    return resp.json()
                except Exception:
                    pass
            return {"success": True}

    async def get_and_delete_oauth_state(self, state: str) -> dict:
        """
        Retrieve and delete the transient OAuth state token immediately (one-time validation).
        """
        async with httpx.AsyncClient() as client:
            # Query state record
            resp = await client.get(
                f"{self.url}/rest/v1/gmail_oauth_states?state=eq.{state}",
                headers=self.headers
            )
            resp.raise_for_status()
            states = []
            if resp.text.strip():
                try:
                    states = resp.json()
                except Exception:
                    pass
            if not states:
                return None
            
            state_record = states[0]
            
            # Delete state immediately to prevent replay attacks
            del_resp = await client.delete(
                f"{self.url}/rest/v1/gmail_oauth_states?state=eq.{state}",
                headers=self.headers
            )
            del_resp.raise_for_status()
            
            return state_record

    async def save_order_email(self, email_data: dict) -> dict:
        """
        Save a single order email metadata record using UPSERT.
        """
        headers = self.headers.copy()
        headers["Prefer"] = "resolution=merge-duplicates,return=representation"
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.url}/rest/v1/order_emails?on_conflict=gmail_message_id",
                headers=headers,
                json=email_data
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    return resp.json()
                except Exception:
                    pass
            return {"success": True}

    async def save_order_emails_bulk(self, emails_data: list) -> list:
        """
        Bulk save order email metadata records using UPSERT.
        """
        if not emails_data:
            return []
        headers = self.headers.copy()
        headers["Prefer"] = "resolution=merge-duplicates,return=representation"
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.url}/rest/v1/order_emails?on_conflict=gmail_message_id",
                headers=headers,
                json=emails_data
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    return resp.json()
                except Exception:
                    pass
            return []

    async def get_order_emails(self, user_id: str) -> list:
        """
        Get all order emails for a specific user.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/order_emails?user_id=eq.{user_id}&order=received_at.desc",
                headers=self.headers
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    return resp.json()
                except Exception:
                    pass
            return []
