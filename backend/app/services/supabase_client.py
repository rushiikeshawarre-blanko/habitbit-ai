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

    async def update_order_email_body(self, gmail_message_id: str, html_body: str, text_body: str, content_hash: str = None) -> dict:
        """
        Update the html_body, text_body, content_hash, and body_fetched fields for an email.
        """
        headers = self.headers.copy()
        headers["Prefer"] = "return=representation"
        payload = {
            "html_body": html_body,
            "text_body": text_body,
            "body_fetched": True
        }
        if content_hash:
            payload["content_hash"] = content_hash
            
        async with httpx.AsyncClient() as client:
            resp = await client.patch(
                f"{self.url}/rest/v1/order_emails?gmail_message_id=eq.{gmail_message_id}",
                headers=headers,
                json=payload
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    res = resp.json()
                    return res[0] if res else {"success": True}
                except Exception:
                    pass
            return {"success": True}

    async def update_order_email_duplicate(self, gmail_message_id: str, content_hash: str) -> dict:
        """
        Flag an email as a duplicate by content hash to prevent duplicate parsing.
        """
        headers = self.headers.copy()
        headers["Prefer"] = "return=representation"
        async with httpx.AsyncClient() as client:
            resp = await client.patch(
                f"{self.url}/rest/v1/order_emails?gmail_message_id=eq.{gmail_message_id}",
                headers=headers,
                json={
                    "content_hash": content_hash,
                    "body_fetched": True,
                    "classification": "DUPLICATE",
                    "imported": False
                }
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    res = resp.json()
                    return res[0] if res else {}
                except Exception:
                    pass
            return {}

    async def get_email_by_content_hash(self, user_id: str, content_hash: str) -> list:
        """
        Check if an email with the given content hash is already registered for the user.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/order_emails?user_id=eq.{user_id}&content_hash=eq.{content_hash}&limit=1",
                headers=self.headers
            )
            resp.raise_for_status()
            return resp.json() if resp.text.strip() else []

    async def get_unfetched_order_emails(self, user_id: str) -> list:
        """
        Get all ORDER_RESTAURANT emails for a user where body_fetched is False.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/order_emails?user_id=eq.{user_id}&classification=eq.ORDER_RESTAURANT&body_fetched=eq.false&order=received_at.desc",
                headers=self.headers
            )
            resp.raise_for_status()
            return resp.json() if resp.text.strip() else []

    async def get_fetched_order_emails(self, user_id: str) -> list:
        """
        Get all ORDER_RESTAURANT emails for a user where body_fetched is True.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/order_emails?user_id=eq.{user_id}&classification=eq.ORDER_RESTAURANT&body_fetched=eq.true&order=received_at.desc",
                headers=self.headers
            )
            resp.raise_for_status()
            return resp.json() if resp.text.strip() else []

    async def save_order(self, order_data: dict) -> dict:
        """
        Save a single structured order using UPSERT on user_id, platform, order_number.
        """
        headers = self.headers.copy()
        headers["Prefer"] = "resolution=merge-duplicates,return=representation"
        
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.url}/rest/v1/orders?on_conflict=user_id,platform,order_number",
                headers=headers,
                json=order_data
            )
            resp.raise_for_status()
            if resp.text.strip():
                res = resp.json()
                return res[0] if res else {}
            return {}

    async def save_order_items(self, order_id: str, items: list) -> list:
        """
        Delete old items for the order and bulk insert new items.
        """
        async with httpx.AsyncClient() as client:
            # Delete old items
            await client.delete(
                f"{self.url}/rest/v1/order_items?order_id=eq.{order_id}",
                headers=self.headers
            )
            if not items:
                return []
            
            payload = []
            for item in items:
                payload.append({
                    "order_id": order_id,
                    "item_name": item["item_name"],
                    "quantity": item["quantity"],
                    "item_price": item.get("item_price")
                })
            
            headers = self.headers.copy()
            headers["Prefer"] = "return=representation"
            resp = await client.post(
                f"{self.url}/rest/v1/order_items",
                headers=headers,
                json=payload
            )
            resp.raise_for_status()
            return resp.json() if resp.text.strip() else []

    async def get_orders(self, user_id: str) -> list:
        """
        Get all orders with nested order items for a specific user, sorted by ordered_at descending.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/orders?user_id=eq.{user_id}&select=*,order_items(*)&order=ordered_at.desc",
                headers=self.headers
            )
            resp.raise_for_status()
            return resp.json() if resp.text.strip() else []

    async def get_food_classification(self, normalized_food_name: str) -> dict:
        """
        Retrieve a food classification cache entry by normalized food name.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/food_classifications",
                params={"normalized_food_name": f"eq.{normalized_food_name}"},
                headers=self.headers
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    results = resp.json()
                    return results[0] if results else None
                except Exception:
                    pass
            return None

    async def get_food_classifications_batch(self, normalized_food_names: list) -> dict:
        """
        Retrieve multiple food classifications in a single request and return as a dict keyed by normalized_food_name.
        """
        if not normalized_food_names:
            return {}
        
        # Double-quote names and escape nested double quotes with a backslash to handle special characters safely in PostgREST
        quoted_names = []
        for name in normalized_food_names:
            escaped_name = name.replace('"', '\\"')
            quoted_names.append(f'"{escaped_name}"')
        filter_val = f"in.({','.join(quoted_names)})"
        
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/food_classifications",
                params={"normalized_food_name": filter_val},
                headers=self.headers
            )
            resp.raise_for_status()
            records = resp.json() if resp.text.strip() else []
            return {rec["normalized_food_name"]: rec for rec in records}

    async def save_food_classification(self, classification_data: dict) -> dict:
        """
        Create or update a food classification record using UPSERT on normalized_food_name.
        """
        headers = self.headers.copy()
        headers["Prefer"] = "resolution=merge-duplicates,return=representation"
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.url}/rest/v1/food_classifications?on_conflict=normalized_food_name",
                headers=headers,
                json=classification_data
            )
            resp.raise_for_status()
            if resp.text.strip():
                try:
                    res = resp.json()
                    return res[0] if res else {}
                except Exception:
                    pass
            return {}

    async def save_food_classifications_bulk(self, classifications_data: list) -> list:
        """
        Bulk save or update food classification records using UPSERT on normalized_food_name.
        """
        if not classifications_data:
            return []
        headers = self.headers.copy()
        headers["Prefer"] = "resolution=merge-duplicates,return=representation"
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.url}/rest/v1/food_classifications?on_conflict=normalized_food_name",
                headers=headers,
                json=classifications_data
            )
            resp.raise_for_status()
            return resp.json() if resp.text.strip() else []

    async def get_uncategorized_foods(self) -> list:
        """
        Get all unique raw food item names from order_items that don't have completed classifications yet.
        """
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.url}/rest/v1/order_items?select=item_name",
                headers=self.headers
            )
            resp.raise_for_status()
            raw_items = resp.json() if resp.text.strip() else []
            
            resp_class = await client.get(
                f"{self.url}/rest/v1/food_classifications?status=eq.Completed&select=normalized_food_name",
                headers=self.headers
            )
            resp_class.raise_for_status()
            classified_foods = resp_class.json() if resp_class.text.strip() else []
            
        classified_set = {f["normalized_food_name"].lower() for f in classified_foods}
        
        from app.services.food_normalizer import normalize_food_name
        
        uncategorized_raw = []
        seen_normalized = set()
        
        for item in raw_items:
            raw_name = item.get("item_name")
            if not raw_name:
                continue
            norm_name = normalize_food_name(raw_name)
            if norm_name.lower() not in classified_set and norm_name.lower() not in seen_normalized:
                seen_normalized.add(norm_name.lower())
                uncategorized_raw.append(raw_name)
                
        return uncategorized_raw



