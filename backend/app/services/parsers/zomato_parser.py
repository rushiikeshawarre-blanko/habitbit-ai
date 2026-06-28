import re
from bs4 import BeautifulSoup
from app.services.parsers.base_parser import BaseParser

def clean_restaurant_name(name: str) -> str:
    if not name:
        return ""
    name = re.split(r'\s*-\s*', name)[0]
    name = re.sub(r'\s*\(.*\)', '', name)
    return name.strip()

class ZomatoParser(BaseParser):
    def can_parse(self, platform: str) -> bool:
        return platform.lower() == "zomato"

    def parse(self, html_content: str) -> dict:
        soup = BeautifulSoup(html_content, "html.parser")
        restaurant_name = None
        order_id = None
        grand_total = 0.0
        items = []
        
        strings = list(soup.stripped_strings)
        for s in strings:
            rest_match = re.search(r'Thank\s+you\s+for\s+ordering\s+from\s+(.+)', s, re.IGNORECASE)
            if rest_match:
                restaurant_name = clean_restaurant_name(rest_match.group(1).strip())
                
            id_match = re.search(r'ORDER\s+ID:\s*([a-zA-Z0-9\-]+)', s, re.IGNORECASE)
            if id_match:
                order_id = id_match.group(1).strip()
                
            total_match = re.search(r'Total\s+paid\s*-\s*(?:₹|Rs\.?|rs)?\s*([\d\.,]+)', s, re.IGNORECASE)
            if total_match:
                grand_total = float(total_match.group(1).replace(",", ""))
                
            item_match = re.match(r'^(\d+)\s*[xX]\s*(.+)$', s)
            if item_match:
                qty = int(item_match.group(1))
                name = item_match.group(2).strip()
                if len(name) < 100 and "total paid" not in name.lower() and "order id" not in name.lower():
                    items.append({"name": name, "quantity": qty, "price": None})
                    
        return {
            "restaurant_name": restaurant_name,
            "order_id": order_id,
            "order_date": None,
            "items": items,
            "subtotal": grand_total,
            "discount": 0.0,
            "taxes": 0.0,
            "delivery_fee": 0.0,
            "grand_total": grand_total
        }
