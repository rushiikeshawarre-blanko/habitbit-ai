import re
from bs4 import BeautifulSoup
from app.services.parsers.base_parser import BaseParser

def clean_restaurant_name(name: str) -> str:
    if not name:
        return ""
    name = re.split(r'\s*-\s*', name)[0]
    name = re.sub(r'\s*\(.*\)', '', name)
    return name.strip()

class SwiggyParser(BaseParser):
    def can_parse(self, platform: str) -> bool:
        return platform.lower() == "swiggy"

    def parse(self, html_content: str) -> dict:
        soup = BeautifulSoup(html_content, "html.parser")
        strings = list(soup.stripped_strings)
        strings_clean = [s.strip() for s in strings]
        
        # Detect if Layout B (contains 'ORDER JOURNEY' or 'BILL DETAILS')
        is_layout_b = False
        if "ORDER JOURNEY" in strings_clean or "BILL DETAILS" in strings_clean:
            is_layout_b = True
            
        order_id = None
        restaurant_name = None
        order_date = None
        items = []
        subtotal = 0.0
        discount = 0.0
        taxes = 0.0
        delivery_fee = 0.0
        grand_total = 0.0
        
        def clean_price(val_str):
            if not val_str:
                return 0.0
            val_str_clean = val_str.lower().strip()
            if "free" in val_str_clean:
                return 0.0
            # Remove non-numeric characters except dots and minus
            cleaned = re.sub(r'[^\d.\-]', '', val_str)
            if not cleaned:
                return 0.0
            try:
                return abs(float(cleaned))
            except ValueError:
                return 0.0

        if is_layout_b:
            # Layout B parsing logic
            # 1. Order ID
            for idx, s in enumerate(strings_clean):
                if s == "Order ID:":
                    if idx + 1 < len(strings_clean):
                        order_id = strings_clean[idx + 1]
                        break
            if not order_id:
                for s in strings_clean:
                    m = re.search(r'Order\s+ID:\s*(\d+)', s, re.I)
                    if m:
                        order_id = m.group(1)
                        break
                        
            # 2. Restaurant Name
            for idx, s in enumerate(strings_clean):
                if s == "ORDER JOURNEY":
                    if idx + 1 < len(strings_clean):
                        restaurant_name = clean_restaurant_name(strings_clean[idx + 1])
                        break
                        
            # 3. Order Placed Date
            try:
                oj_idx = strings_clean.index("ORDER JOURNEY")
                candidate_date = strings_clean[oj_idx + 3]
                if "," in candidate_date and ("am" in candidate_date.lower() or "pm" in candidate_date.lower()):
                    order_date = candidate_date
            except (ValueError, IndexError):
                pass
                
            # 4. Items and Bill details
            bill_details_idx = -1
            try:
                bill_details_idx = strings_clean.index("BILL DETAILS")
            except ValueError:
                pass
                
            if bill_details_idx != -1:
                i = bill_details_idx + 1
                while i < len(strings_clean):
                    s = strings_clean[i]
                    if s == "Disclaimer" or s.startswith("Disclaimer"):
                        break
                        
                    # Match item: "Item Name x1" or "Item Name x 1"
                    m_item = re.match(r'^(.+?)\s*[xX]\s*(\d+)$', s)
                    if m_item:
                        name = m_item.group(1).strip()
                        qty = int(m_item.group(2))
                        price = 0.0
                        if i + 1 < len(strings_clean):
                            price_str = strings_clean[i + 1]
                            if "₹" in price_str or "rs" in price_str.lower() or re.match(r'^(?:₹|rs|\d|\s|\.|\W)+$', price_str, re.I):
                                price = clean_price(price_str)
                                i += 1
                        items.append({"name": name, "quantity": qty, "price": price})
                    else:
                        label_lower = s.lower()
                        if i + 1 < len(strings_clean):
                            val_str = strings_clean[i + 1]
                            if "₹" in val_str or "free" in val_str.lower() or re.match(r'^(?:₹|rs|\d|\s|\.|\W)+$', val_str, re.I):
                                val = clean_price(val_str)
                                if "discount" in label_lower:
                                    discount = val
                                elif "delivery fee" in label_lower:
                                    delivery_fee = val
                                elif "taxes" in label_lower or ("gst" in label_lower and "platform" not in label_lower and "packaging" not in label_lower):
                                    taxes += val
                                elif "paid via" in label_lower or "order total" in label_lower or "total paid" in label_lower:
                                    grand_total = val
                                i += 1
                    i += 1
            subtotal = sum(item["price"] for item in items)
            
        else:
            # Layout A parsing logic
            order_no_elem = soup.find(string=lambda t: t and "Order No:" in t)
            if order_no_elem:
                try:
                    idx = strings_clean.index(order_no_elem.strip())
                    candidate = strings_clean[idx+1]
                    if re.match(r'^\d+$', candidate):
                        order_id = candidate
                except (ValueError, IndexError):
                    pass
            if not order_id:
                match = re.search(r'Order No:\s*(\d+)', soup.get_text(), re.IGNORECASE)
                if match:
                    order_id = match.group(1)
                    
            rest_elem = soup.find(string=lambda t: t and t.strip() == "Restaurant")
            if rest_elem:
                try:
                    idx = strings_clean.index(rest_elem.strip())
                    restaurant_name = clean_restaurant_name(strings_clean[idx+1])
                except (ValueError, IndexError):
                    pass
            if not restaurant_name:
                rest_elem2 = soup.find(string=lambda t: t and "Ordered from:" in t)
                if rest_elem2:
                    try:
                        idx = strings_clean.index(rest_elem2.strip())
                        restaurant_name = clean_restaurant_name(strings_clean[idx+1])
                    except (ValueError, IndexError):
                        pass
                        
            date_elem = soup.find(string=lambda t: t and "Order placed at" in t)
            if date_elem:
                try:
                    idx = strings_clean.index(date_elem.strip())
                    order_date = strings_clean[idx+1]
                except (ValueError, IndexError):
                    pass
                    
            item_header = soup.find(string=lambda t: t and "Item Name" in t)
            if item_header:
                table = item_header.find_parent("table")
                if table:
                    for row in table.find_all("tr"):
                        cells = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
                        if len(cells) == 3:
                            name, qty_str, price_str = cells
                            if name == "Item Name" or not name.strip():
                                continue
                            try:
                                qty = int(qty_str)
                                price = clean_price(price_str)
                                items.append({"name": name, "quantity": qty, "price": price})
                            except (ValueError, TypeError):
                                pass
                        elif len(cells) == 2:
                            label, val_str = cells
                            label_clean = label.lower().strip()
                            val = clean_price(val_str)
                            if "item total" in label_clean:
                                subtotal = val
                            elif "discount" in label_clean:
                                discount = val
                            elif "delivery fee" in label_clean:
                                delivery_fee = val
                            elif "taxes" in label_clean:
                                taxes = val
                            elif "order total" in label_clean:
                                grand_total = val
                                
        return {
            "restaurant_name": restaurant_name,
            "order_id": order_id,
            "order_date": order_date,
            "items": items,
            "subtotal": subtotal,
            "discount": discount,
            "taxes": taxes,
            "delivery_fee": delivery_fee,
            "grand_total": grand_total
        }
