import httpx
from app.core.config import settings

class GmailService:
    @staticmethod
    async def refresh_access_token(refresh_token: str) -> dict:
        """
        Refresh the Google access token using the long-lived refresh token.
        Returns a dict containing 'access_token', 'expires_in', and other fields.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token"
                }
            )
            if resp.status_code == 200:
                return resp.json()
            else:
                raise Exception(f"Failed to refresh access token: {resp.text}")

    @staticmethod
    async def validate_token(refresh_token: str) -> bool:
        """
        Validate if the refresh token is valid by attempting to refresh the access token.
        Returns True if successful, False otherwise.
        """
        try:
            data = await GmailService.refresh_access_token(refresh_token)
            return "access_token" in data
        except Exception:
            return False

    @staticmethod
    def get_gmail_client(access_token: str) -> httpx.AsyncClient:
        """
        Return a preconfigured AsyncClient configured to make requests to the Google Gmail API.
        """
        return httpx.AsyncClient(
            base_url="https://gmail.googleapis.com/gmail/v1/users/me/",
            headers={"Authorization": f"Bearer {access_token}"}
        )

    @staticmethod
    async def search_swiggy_emails(access_token: str, page_token: str = None) -> dict:
        """
        Search for Swiggy order emails within the last 2 years.
        """
        async with GmailService.get_gmail_client(access_token) as client:
            params = {"q": "newer_than:2y (from:swiggy.com OR subject:(Swiggy))"}
            if page_token:
                params["pageToken"] = page_token
            resp = await client.get("messages", params=params)
            resp.raise_for_status()
            return resp.json()

    @staticmethod
    async def search_zomato_emails(access_token: str, page_token: str = None) -> dict:
        """
        Search for Zomato order emails within the last 2 years.
        """
        async with GmailService.get_gmail_client(access_token) as client:
            params = {"q": "newer_than:2y (from:zomato.com OR subject:(Zomato))"}
            if page_token:
                params["pageToken"] = page_token
            resp = await client.get("messages", params=params)
            resp.raise_for_status()
            return resp.json()

    @staticmethod
    async def get_message_metadata(access_token: str, message_id: str) -> dict:
        """
        Retrieve Gmail message metadata (headers/snippet) without fetching attachments or body.
        """
        async with GmailService.get_gmail_client(access_token) as client:
            resp = await client.get(
                f"messages/{message_id}",
                params={
                    "format": "metadata",
                    "metadataHeaders": ["From", "Subject", "Date"]
                }
            )
            resp.raise_for_status()
            return resp.json()

    @staticmethod
    async def get_full_message(access_token: str, message_id: str) -> dict:
        """
        Retrieve Gmail message body and headers with format=full.
        Extracts headers, html_body, and text_body.
        """
        async with GmailService.get_gmail_client(access_token) as client:
            resp = await client.get(
                f"messages/{message_id}",
                params={"format": "full"}
            )
            resp.raise_for_status()
            data = resp.json()
            
        payload = data.get("payload", {})
        headers = payload.get("headers", [])
        
        # Extract body recursively from MIME parts
        import base64
        
        def extract_body(part):
            html_body = ""
            text_body = ""
            
            mime_type = part.get("mimeType", "")
            parts = part.get("parts", [])
            body_data = part.get("body", {}).get("data", "")
            
            if body_data:
                decoded = base64.urlsafe_b64decode(body_data).decode("utf-8", errors="ignore")
                if mime_type == "text/html":
                    html_body = decoded
                elif mime_type == "text/plain":
                    text_body = decoded
                    
            for p in parts:
                h, t = extract_body(p)
                if h:
                    html_body += h
                if t:
                    text_body += t
                    
            return html_body, text_body
            
        html_content, text_content = extract_body(payload)
        
        return {
            "headers": headers,
            "html_body": html_content,
            "text_body": text_content
        }

