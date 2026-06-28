import logging
import re
from datetime import datetime, timezone
from app.services.parsers.swiggy_parser import SwiggyParser
from app.services.parsers.zomato_parser import ZomatoParser

logger = logging.getLogger(__name__)

class OrderParserService:
    def __init__(self):
        self.parsers = [SwiggyParser(), ZomatoParser()]

    def parse_email_content(self, platform: str, html_body: str, received_at_str: str) -> dict:
        """
        Parses raw email HTML content, validates the results, and returns structured data.
        """
        # Choose parser
        parser = None
        for p in self.parsers:
            if p.can_parse(platform):
                parser = p
                break
                
        if not parser:
            return {
                "parsed": False,
                "parse_error": f"No parser found for platform '{platform}'"
            }
            
        try:
            parsed_data = parser.parse(html_body)
            
            # Validation Rules:
            # 1. Restaurant missing
            # 2. Total missing
            # 3. Zero food items
            if not parsed_data.get("restaurant_name"):
                return {
                    "parsed": False,
                    "parse_error": "Validation failed: Restaurant name missing"
                }
            if parsed_data.get("grand_total") is None or parsed_data.get("grand_total") <= 0:
                return {
                    "parsed": False,
                    "parse_error": "Validation failed: Grand total missing or zero"
                }
            if not parsed_data.get("items"):
                return {
                    "parsed": False,
                    "parse_error": "Validation failed: Zero food items parsed"
                }
                
            # Parse order placed date (fallback to email received_at date if missing or unparseable)
            ordered_at = received_at_str
            if parsed_data.get("order_date"):
                try:
                    # Clean up order_date and try to parse
                    date_clean = re.sub(r'\s+', ' ', parsed_data["order_date"]).strip()
                    # Strip day of week if present (e.g. "Saturday, ")
                    date_clean = re.sub(r'^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s*', '', date_clean, flags=re.I)
                    
                    dt = None
                    
                    # Try format 1: "December 13, 2025 10:05 PM" or "October 8, 2024 8:39 PM"
                    try:
                        dt = datetime.strptime(date_clean, "%B %d, %Y %I:%M %p")
                    except ValueError:
                        try:
                            # Try short month name: "Dec 13, 2025 10:05 PM"
                            dt = datetime.strptime(date_clean, "%b %d, %Y %I:%M %p")
                        except ValueError:
                            pass
                    
                    # Try format 2: "Feb 26, 7:29 PM" (which needs year appended)
                    if not dt:
                        year = datetime.now(timezone.utc).year
                        if received_at_str:
                            try:
                                dt_received = datetime.fromisoformat(received_at_str.replace("Z", "+00:00"))
                                year = dt_received.year
                            except Exception:
                                pass
                        
                        try:
                            dt = datetime.strptime(f"{date_clean} {year}", "%b %d, %I:%M %p %Y")
                        except ValueError:
                            dt = datetime.strptime(f"{date_clean} {year}", "%B %d, %I:%M %p %Y")
                    
                    if dt:
                        # Make it tz-aware to match received_at timezone (usually UTC or offset)
                        if received_at_str:
                            dt_received = datetime.fromisoformat(received_at_str.replace("Z", "+00:00"))
                            dt = dt.replace(tzinfo=dt_received.tzinfo)
                        else:
                            dt = dt.replace(tzinfo=timezone.utc)
                        ordered_at = dt.isoformat()
                except Exception as e:
                    logger.warning(f"Failed to parse order_date '{parsed_data['order_date']}', using fallback: {e}")
                    
            return {
                "parsed": True,
                "parsed_at": datetime.now(timezone.utc).isoformat(),
                "parser_version": "v1",
                "restaurant_name": parsed_data["restaurant_name"],
                "order_number": parsed_data["order_id"],
                "ordered_at": ordered_at,
                "subtotal": parsed_data.get("subtotal"),
                "taxes": parsed_data.get("taxes"),
                "delivery_fee": parsed_data.get("delivery_fee"),
                "discount": parsed_data.get("discount"),
                "total_amount": parsed_data.get("grand_total"),
                "items": parsed_data["items"]
            }
            
        except Exception as e:
            logger.error(f"Parser exception for platform {platform}: {e}", exc_info=True)
            return {
                "parsed": False,
                "parse_error": f"Parser exception: {str(e)}"
            }
