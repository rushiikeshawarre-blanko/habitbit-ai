import logging
from datetime import datetime, timezone
from app.services.gmail_service import GmailService
from app.services.supabase_client import SupabaseClient

logger = logging.getLogger(__name__)
supabase_client = SupabaseClient()

class EmailImportService:
    @staticmethod
    def classify_email(source: str, subject: str, snippet: str) -> str:
        """
        Classifies an email from Swiggy or Zomato using subject and snippet signals.
        Returns: 'ORDER_RESTAURANT', 'ORDER_GROCERY', 'ORDER_CANCELLED', 'ORDER_PAYMENT_ONLY', 'MEMBERSHIP', or 'PROMOTIONAL'.
        """
        sub_lower = (subject or "").lower()
        snip_lower = (snippet or "").lower()
        src_lower = (source or "").lower()

        # Check memberships first (Zomato Gold, Swiggy One, Membership, Renewal, Subscription)
        membership_keywords = ["membership", "renewal", "subscription", "zomato gold", "swiggy one"]
        if any(kw in sub_lower for kw in membership_keywords) or any(kw in snip_lower for kw in membership_keywords):
            return "MEMBERSHIP"

        # Check cancelled orders
        cancelled_keywords = ["cancelled", "refund"]
        if any(kw in sub_lower for kw in cancelled_keywords) or any(kw in snip_lower for kw in cancelled_keywords):
            return "ORDER_CANCELLED"

        # Check Instamart / grocery orders
        grocery_keywords = ["instamart", "grocery", "groceries", "household"]
        if any(kw in sub_lower for kw in grocery_keywords) or any(kw in snip_lower for kw in grocery_keywords):
            return "ORDER_GROCERY"

        # Check dining payment receipts
        payment_keywords = ["bill payment", "payment completed", "payment confirmation"]
        if any(kw in sub_lower for kw in payment_keywords) or any(kw in snip_lower for kw in payment_keywords):
            return "ORDER_PAYMENT_ONLY"

        # Check source-specific restaurant order matches (brand search guarantees the source)
        if src_lower == "zomato":
            zomato_order_keywords = ["your zomato order from", "order id", "thank you for ordering", "delivered"]
            if any(kw in sub_lower for kw in zomato_order_keywords) or any(kw in snip_lower for kw in zomato_order_keywords):
                return "ORDER_RESTAURANT"
        elif src_lower == "swiggy":
            swiggy_order_keywords = ["your swiggy order", "order no", "delivered", "your order was delivered", "swiggy gourmet"]
            if any(kw in sub_lower for kw in swiggy_order_keywords) or any(kw in snip_lower for kw in swiggy_order_keywords):
                return "ORDER_RESTAURANT"

        # Check promotional and general non-order keywords
        promo_keywords = [
            "discount", "off", "promo", "deal", "cashback", "introducing", "try our", "flat", "coupon", "exclusive offer",
            "points", "earn", "reward", "flight", "win", "digest", "nifty", "market", "stocks", "shares", "net loss", "alert",
            "table booking", "booking"
        ]
        if any(kw in sub_lower for kw in promo_keywords) or any(kw in snip_lower for kw in promo_keywords):
            return "PROMOTIONAL"

        return "PROMOTIONAL"

    @staticmethod
    async def import_swiggy_emails(user_id: str) -> int:
        """
        Refresh credentials, query Gmail for Swiggy emails, extract metadata, and save order emails.
        Returns the count of ORDER_RESTAURANT emails saved.
        """
        stats = await EmailImportService._import_source_emails(user_id, "swiggy")
        return stats["orders_restaurant"]

    @staticmethod
    async def import_zomato_emails(user_id: str) -> int:
        """
        Refresh credentials, query Gmail for Zomato emails, extract metadata, and save order emails.
        Returns the count of ORDER_RESTAURANT emails saved.
        """
        stats = await EmailImportService._import_source_emails(user_id, "zomato")
        return stats["orders_restaurant"]

    @staticmethod
    async def import_all_order_emails(user_id: str) -> dict:
        """
        Perform sequential import of Swiggy and Zomato emails.
        Returns a dictionary of discovery and filter statistics.
        """
        swiggy_stats = await EmailImportService._import_source_emails(user_id, "swiggy")
        zomato_stats = await EmailImportService._import_source_emails(user_id, "zomato")
        
        return {
            "swiggy_found": swiggy_stats["found"],
            "zomato_found": zomato_stats["found"],
            "orders_restaurant": swiggy_stats["orders_restaurant"] + zomato_stats["orders_restaurant"],
            "orders_grocery": swiggy_stats["orders_grocery"] + zomato_stats["orders_grocery"],
            "orders_cancelled": swiggy_stats["orders_cancelled"] + zomato_stats["orders_cancelled"],
            "orders_payment_only": swiggy_stats["orders_payment_only"] + zomato_stats["orders_payment_only"],
            "memberships": swiggy_stats["memberships"] + zomato_stats["memberships"],
            "promotions": swiggy_stats["promotions"] + zomato_stats["promotions"]
        }

    @staticmethod
    async def _import_source_emails(user_id: str, source: str) -> dict:
        stats = {
            "found": 0,
            "orders_restaurant": 0,
            "orders_grocery": 0,
            "orders_cancelled": 0,
            "orders_payment_only": 0,
            "memberships": 0,
            "promotions": 0
        }
        
        # 1. Load user Gmail refresh token
        token_info = await supabase_client.get_gmail_token_by_user_id(user_id)
        if not token_info or not token_info.get("refresh_token") or not token_info.get("gmail_connected"):
            logger.warning(f"Gmail not connected or refresh token missing for user {user_id}")
            return stats
        
        refresh_token = token_info["refresh_token"]
        
        # 2. Generate access token
        try:
            token_data = await GmailService.refresh_access_token(refresh_token)
            access_token = token_data.get("access_token")
        except Exception as e:
            logger.error(f"Failed to generate access token for user {user_id}: {e}")
            return stats
        
        # 3. Search Gmail
        try:
            if source == "swiggy":
                search_result = await GmailService.search_swiggy_emails(access_token)
            else:
                search_result = await GmailService.search_zomato_emails(access_token)
        except Exception as e:
            logger.error(f"Gmail search failed for source {source} and user {user_id}: {e}")
            return stats
            
        messages = search_result.get("messages", [])
        stats["found"] = len(messages)
        if not messages:
            return stats
            
        # 4. Fetch metadata, classify, and filter
        order_emails_to_save = []
        for msg in messages:
            msg_id = msg["id"]
            thread_id = msg.get("threadId")
            
            try:
                meta = await GmailService.get_message_metadata(access_token, msg_id)
            except Exception as e:
                logger.error(f"Failed to fetch metadata for message {msg_id}: {e}")
                stats["promotions"] += 1
                continue
                
            headers = meta.get("payload", {}).get("headers", [])
            subject = None
            sender = None
            for h in headers:
                name = h.get("name", "").lower()
                val = h.get("value")
                if name == "from":
                    sender = val
                elif name == "subject":
                    subject = val
            
            snippet = meta.get("snippet", "")
            
            # Classify using subject and snippet
            classification = EmailImportService.classify_email(source, subject, snippet)
            
            # Map classification to stats keys
            if classification == "ORDER_RESTAURANT":
                stats["orders_restaurant"] += 1
            elif classification == "ORDER_GROCERY":
                stats["orders_grocery"] += 1
            elif classification == "ORDER_CANCELLED":
                stats["orders_cancelled"] += 1
            elif classification == "ORDER_PAYMENT_ONLY":
                stats["orders_payment_only"] += 1
            elif classification == "MEMBERSHIP":
                stats["memberships"] += 1
            elif classification == "PROMOTIONAL":
                stats["promotions"] += 1
            
            # Convert internalDate (epoch ms string) to UTC datetime ISO string
            internal_date_str = meta.get("internalDate", "0")
            try:
                internal_date_ms = int(internal_date_str)
                dt = datetime.fromtimestamp(internal_date_ms / 1000.0, tz=timezone.utc)
                received_at = dt.isoformat()
            except Exception:
                received_at = datetime.now(timezone.utc).isoformat()
                
            order_emails_to_save.append({
                "user_id": user_id,
                "gmail_message_id": msg_id,
                "gmail_thread_id": thread_id,
                "source": source,
                "sender": sender,
                "subject": subject,
                "received_at": received_at,
                "gmail_label_ids": meta.get("labelIds", []),
                "raw_snippet": snippet,
                "classification": classification,
                "imported": (classification == "ORDER_RESTAURANT")
            })
                
        # 5. Store order emails (bulk upsert)
        if order_emails_to_save:
            try:
                await supabase_client.save_order_emails_bulk(order_emails_to_save)
            except Exception as e:
                logger.error(f"Failed to save order emails bulk to database: {e}")
                
        return stats
