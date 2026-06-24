import re
import json
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class OrderItem(BaseModel):
    name: str
    quantity: int = 1

class ParsedOrder(BaseModel):
    order_id: str
    source: str  # "Zomato", "Swiggy", or "Unknown"
    restaurant_name: str
    order_date: str  # YYYY-MM-DD
    order_time: str = "12:00"  # HH:MM in 24h format
    order_total: float
    items: List[OrderItem]

def parse_time(date_str: str) -> str:
    """Extract HH:MM in 24h format from date_str or return 12:00 default."""
    if not date_str:
        return "12:00"
    date_str = date_str.strip()
    
    # Check PM/AM matches like "09:12 PM" or "8:30 PM" or "8:30pm"
    m = re.search(r'(\d{1,2}):(\d{2})\s*(AM|PM|am|pm)?', date_str)
    if m:
        hr_str, mn_str, meridiem = m.groups()
        hr = int(hr_str)
        mn = int(mn_str)
        if meridiem:
            if meridiem.lower() == "pm" and hr < 12:
                hr += 12
            elif meridiem.lower() == "am" and hr == 12:
                hr = 0
        return f"{hr:02d}:{mn:02d}"
        
    # Check ISO matches like "2026-06-21 14:35:00" or "T14:35"
    m_iso = re.search(r'[T\s](\d{2}):(\d{2})', date_str)
    if m_iso:
        return f"{m_iso.group(1)}:{m_iso.group(2)}"
        
    return "12:00"

def clean_restaurant_name(name: str) -> str:
    """Clean common suffixes or extra info from restaurant names."""
    if not name:
        return "Unknown Restaurant"
    name = re.sub(r'\s*-\s*(Koramangala|Indiranagar|Whitefield|HSR|MG Road|Jayanagar|Malleshwaram|Bellandur|Electronic City|BTM|Ory).*', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s*\(.*\)', '', name)  # Remove brackets
    return name.strip()

def parse_date(date_str: str) -> str:
    """Parse various date formats into standardized YYYY-MM-DD."""
    if not date_str:
        return datetime.now().strftime("%Y-%m-%d")
    
    date_str = date_str.strip()
    
    # Try common formats
    formats = [
        "%Y-%m-%d",                     # 2026-06-21
        "%d %b %Y",                     # 21 Jun 2026
        "%d-%b-%Y",                     # 21-Jun-2026
        "%b %d, %Y",                    # Jun 21, 2026
        "%Y/%m/%d",                     # 2026/06/21
        "%d %B %Y",                     # 21 June 2026
    ]
    
    # Clean string if it contains time or day of week
    # e.g., "Sun, Jun 14, 2026, 09:12 PM" -> "Jun 14, 2026"
    cleaned = date_str
    # Remove day of week (e.g. "Sun, ")
    cleaned = re.sub(r'^(Mon|Tue|Wed|Thu|Fri|Sat|Sun),\s*', '', cleaned, flags=re.IGNORECASE)
    # Remove time (e.g. ", 09:12 PM" or " at 8:30 PM")
    cleaned = re.sub(r'(,|\s+at)?\s*\d{1,2}:\d{2}\s*(AM|PM|am|pm).*$', '', cleaned)
    cleaned = re.sub(r'\s+\d{1,2}:\d{2}:\d{2}.*$', '', cleaned)
    cleaned = cleaned.strip()
    
    for fmt in formats:
        try:
            return datetime.strptime(cleaned, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
            
    # Try direct matches for things like "21 Jun 2026" or "June 21 2026"
    try:
        # Fallback to dateutil if available, or just do regex-based extraction
        # Match dd mmm yyyy
        m = re.search(r'(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})', cleaned)
        if m:
            day, month_str, year = m.groups()
            for fmt_m in ["%b", "%B"]:
                try:
                    dt = datetime.strptime(f"{day} {month_str[:3]} {year}", "%d %b %Y")
                    return dt.strftime("%Y-%m-%d")
                except ValueError:
                    pass
    except Exception:
        pass
        
    return datetime.now().strftime("%Y-%m-%d")  # Fallback

def parse_json_history(content: str) -> List[ParsedOrder]:
    """Parse JSON exported data from Zomato/Swiggy."""
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return []
        
    if not isinstance(data, list):
        # Could be wrapped in a dict
        if isinstance(data, dict):
            for val in data.values():
                if isinstance(val, list):
                    data = val
                    break
            else:
                return []
        else:
            return []
            
    orders = []
    for index, item in enumerate(data):
        try:
            # Detect schema
            # Swiggy extension style:
            # {"order_id": "...", "restaurant": "...", "date": "...", "amount": 120, "items": [{"name": "...", "quantity": 1}]}
            # Or Zomato GDPR style
            order_id = item.get("order_id") or item.get("order_number") or item.get("id") or f"order_{index}"
            restaurant = item.get("restaurant") or item.get("restaurant_name") or item.get("name") or "Unknown Restaurant"
            date_raw = item.get("date") or item.get("order_date") or item.get("order_time") or item.get("orderDateTime") or ""
            amount_raw = item.get("amount") or item.get("total_amount") or item.get("totalAmount") or item.get("order_total") or 0.0
            
            try:
                amount = float(re.sub(r'[^\d.]', '', str(amount_raw)))
            except (ValueError, TypeError):
                amount = 0.0
                
            items_raw = item.get("items") or []
            parsed_items = []
            
            if isinstance(items_raw, list):
                for it in items_raw:
                    if isinstance(it, dict):
                        parsed_items.append(OrderItem(
                            name=it.get("name") or it.get("item_name") or "Unknown Item",
                            quantity=int(it.get("quantity") or it.get("qty") or 1)
                        ))
                    elif isinstance(it, str):
                        parsed_items.append(OrderItem(name=it, quantity=1))
            elif isinstance(items_raw, str):
                # Comma separated
                for it in items_raw.split(","):
                    it = it.strip()
                    if it:
                        # Extract quantity if e.g. "Pizza x 2" or "2 x Pizza"
                        qty = 1
                        m = re.match(r'^(\d+)\s*x\s*(.+)$', it, re.IGNORECASE)
                        if m:
                            qty = int(m.group(1))
                            it = m.group(2)
                        else:
                            m2 = re.match(r'^(.+)\s*x\s*(\d+)$', it, re.IGNORECASE)
                            if m2:
                                it = m2.group(1)
                                qty = int(m2.group(2))
                        parsed_items.append(OrderItem(name=it.strip(), quantity=qty))
                        
            # Source detection
            source = "Unknown"
            lower_keys = [k.lower() for k in item.keys()]
            if "swiggy" in str(item).lower() or "order_id" in item or "deliverydatetime" in lower_keys:
                source = "Swiggy"
            if "zomato" in str(item).lower() or "order_number" in item or "totalbill" in lower_keys:
                source = "Zomato"
            if source == "Unknown":
                # Default guess based on key conventions
                source = "Swiggy" if "orderDateTime" in item or "restaurant" in item else "Zomato"
                
            orders.append(ParsedOrder(
                order_id=str(order_id),
                source=source,
                restaurant_name=clean_restaurant_name(restaurant),
                order_date=parse_date(date_raw),
                order_time=parse_time(date_raw),
                order_total=amount,
                items=parsed_items
            ))
        except Exception as e:
            print(f"Error parsing JSON order row at index {index}: {e}")
            continue
            
    return orders

def parse_csv_history(file_path: str) -> List[ParsedOrder]:
    """Parse CSV exported data from Zomato/Swiggy using pandas."""
    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        return []
        
    # Clean column names
    df.columns = [col.strip().lower().replace("_", " ").replace("  ", " ") for col in df.columns]
    
    # Try to identify core columns
    col_order_id = next((c for c in df.columns if "order id" in c or "order number" in c or "id" in c), None)
    col_restaurant = next((c for c in df.columns if "restaurant" in c or "outlet" in c or "merchant" in c), None)
    col_date = next((c for c in df.columns if "date" in c or "time" in c or "placed" in c), None)
    col_price = next((c for c in df.columns if "total" in c or "price" in c or "amount" in c or "cost" in c or "bill" in c), None)
    col_items = next((c for c in df.columns if "item" in c or "dish" in c or "orders" in c or "food" in c), None)
    col_qty = next((c for c in df.columns if "quantity" in c or "qty" in c or "count" in c), None)
    
    if not col_restaurant or not col_price:
        # Fallback to absolute index if column names match nothing
        cols = list(df.columns)
        if len(cols) >= 3:
            col_restaurant = cols[0]
            col_date = cols[1]
            col_price = cols[2]
            col_items = cols[3] if len(cols) > 3 else None
        else:
            return []
            
    orders_map: Dict[str, ParsedOrder] = {}
    
    for idx, row in df.iterrows():
        try:
            # Extract fields
            row_id = str(row[col_order_id]) if col_order_id else f"csv_{idx}"
            restaurant = str(row[col_restaurant])
            date_raw = str(row[col_date]) if col_date else ""
            
            price_raw = row[col_price]
            try:
                price = float(re.sub(r'[^\d.]', '', str(price_raw)))
            except Exception:
                price = 0.0
                
            items_raw = str(row[col_items]) if col_items else "Unknown Item"
            qty = int(row[col_qty]) if col_qty and not pd.isna(row[col_qty]) else 1
            
            source = "Swiggy" if "swiggy" in str(df.columns).lower() or "swiggy" in str(row).lower() else "Zomato"
            
            # Check if this order ID is already added (e.g. multiline CSV where each row is an item)
            if row_id in orders_map:
                # Add item to existing order
                # If the item column contains multiple comma-separated items
                if "," in items_raw:
                    for it in items_raw.split(","):
                        orders_map[row_id].items.append(OrderItem(name=it.strip(), quantity=1))
                else:
                    orders_map[row_id].items.append(OrderItem(name=items_raw.strip(), quantity=qty))
            else:
                parsed_items = []
                if "," in items_raw:
                    for it in items_raw.split(","):
                        parsed_items.append(OrderItem(name=it.strip(), quantity=1))
                else:
                    parsed_items.append(OrderItem(name=items_raw.strip(), quantity=qty))
                    
                orders_map[row_id] = ParsedOrder(
                    order_id=row_id,
                    source=source,
                    restaurant_name=clean_restaurant_name(restaurant),
                    order_date=parse_date(date_raw),
                    order_time=parse_time(date_raw),
                    order_total=price,
                    items=parsed_items
                )
        except Exception as e:
            print(f"Error parsing CSV row {idx}: {e}")
            continue
            
    return list(orders_map.values())

def parse_raw_text(text: str) -> List[ParsedOrder]:
    """Parse unstructured copy-pasted text from Swiggy/Zomato web interface."""
    orders = []
    
    # We will segment the text by looking for typical block separators like:
    # "ORDER #", "Order ID", "Delivered on", or double newlines with date patterns.
    # Alternatively, split the text by common keywords.
    # Swiggy block starts with Restaurant Name on first line, location on second line, etc.
    # Let's clean the input text
    blocks = []
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    # We can detect blocks by finding lines matching order patterns like "Order #" or dates.
    # Let's scan the lines and group them.
    # An order block usually contains:
    # - A restaurant name (often followed by location)
    # - Order ID/Date line (e.g. "Order #123456789 | Date" or "Order #12345")
    # - A list of items (e.g. "1 x Butter Chicken" or "Veg Fried Rice x 2")
    # - Total paid (e.g. "Total Paid: ₹350" or "Total Bill: 350")
    
    current_block = []
    for line in lines:
        # Check if line looks like the start of a new order block
        # Usually, a line containing "ORDER #" or "Order #" is a strong separator.
        # Or if we see a restaurant name line and we already have some contents in current_block.
        # Swiggy: ORDER #153925010291 | Sun, Jun 14, 2026
        # Zomato: Order #4829103958
        if ("order #" in line.lower() or "order no" in line.lower()) and current_block:
            # Start of a new block, flush current
            # Wait, in copy-pasted list, the restaurant name is usually *before* the Order # line!
            # So if we see "Order #", the block has already started.
            # Let's find boundaries.
            pass
        current_block.append(line)
        
    # Let's write a robust parser by scanning for order patterns.
    # Let's search for "Order #" occurrences in the lines.
    order_line_indices = [i for i, line in enumerate(lines) if "order #" in line.lower() or "order_id" in line.lower() or "order number" in line.lower()]
    
    if not order_line_indices:
        # Try finding dates as separators
        order_line_indices = [i for i, line in enumerate(lines) if re.search(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},\s+\d{4}', line, re.I)]
        
    if not order_line_indices:
        # If no clear separators found, treat the whole block as a single order
        blocks = [lines]
    else:
        # Segment lines into blocks.
        # If the separator is "Order #", the restaurant name is usually 1-2 lines before it.
        start_idx = 0
        for i, sep_idx in enumerate(order_line_indices):
            # The actual start of the block might be 2 lines before the separator (restaurant name)
            block_start = max(start_idx, sep_idx - 2)
            if i > 0:
                # End of previous block is block_start
                blocks.append(lines[start_idx:block_start])
                start_idx = block_start
            if i == len(order_line_indices) - 1:
                blocks.append(lines[block_start:])
                
    for block_idx, block in enumerate(blocks):
        try:
            if len(block) < 3:
                continue
                
            # Parse fields from the block lines
            order_id = f"text_{block_idx}"
            source = "Unknown"
            restaurant = "Unknown Restaurant"
            date_str = ""
            total = 0.0
            items_list = []
            
            # Find order_id line
            order_id_line = next((line for line in block if "order #" in line.lower()), None)
            if order_id_line:
                m_id = re.search(r'order\s*#?\s*([a-z0-9\-]+)', order_id_line, re.IGNORECASE)
                if m_id:
                    order_id = m_id.group(1)
                
                # Check for source
                if "swiggy" in order_id_line.lower():
                    source = "Swiggy"
                elif "zomato" in order_id_line.lower():
                    source = "Zomato"
                    
                # Date is sometimes on the same line, separated by |
                if "|" in order_id_line:
                    parts = order_id_line.split("|")
                    if len(parts) > 1:
                        date_str = parts[1].strip()
            
            # If source is still unknown, guess from keywords in block
            block_text = "\n".join(block).lower()
            if "swiggy" in block_text or "super" in block_text:
                source = "Swiggy"
            elif "zomato" in block_text or "gold" in block_text:
                source = "Zomato"
            else:
                source = "Swiggy"  # Default fallback
                
            # Find date if not found yet
            if not date_str:
                for line in block:
                    # Match dates like "Sun, Jun 14, 2026" or "21 Jun 2026" or "Delivered on Oct 12, 2025"
                    m_date = re.search(r'\b(mon|tue|wed|thu|fri|sat|sun)?\s*,?\s*\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}\s*,?\s*\d{4}\b', line, re.IGNORECASE)
                    m_date2 = re.search(r'\b\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\b', line, re.IGNORECASE)
                    if m_date or m_date2:
                        date_str = line.strip()
                        break
            
            # Find Restaurant Name
            # The restaurant name is typically at the very beginning of the block
            # If the first line is the restaurant name, let's verify it's not a helper text
            if len(block) > 0:
                # Skip status terms like "Delivered", "Cancelled", "Placed"
                candidate = block[0]
                if candidate.lower() in ["delivered", "placed", "cancelled", "swiggy", "zomato", "your orders", "order summary"]:
                    candidate = block[1] if len(block) > 1 else ""
                restaurant = clean_restaurant_name(candidate)
                
            # Find Total Paid
            # Match patterns like: "₹350", "Rs. 350", "Total paid: ₹350.00", "Total Bill: 350"
            for line in block:
                # Check for total bill keywords
                if any(k in line.lower() for k in ["total", "paid", "bill", "amount", "paid:", "bill:"]):
                    m_val = re.search(r'(?:₹|rs\.?|rs)?\s*(\d+(?:\.\d{2})?)', line, re.IGNORECASE)
                    if m_val:
                        total = float(m_val.group(1))
                        break
            
            # If total is still 0, try to find any price marker
            if total == 0.0:
                price_candidates = []
                for line in block:
                    m_val = re.search(r'(?:₹|rs\.?|rs)?\s*(\d+(?:\.\d{2})?)', line, re.IGNORECASE)
                    if m_val:
                        price_candidates.append(float(m_val.group(1)))
                if price_candidates:
                    total = max(price_candidates)  # The largest number is usually the total
                    
            # Parse items
            # Look for lines containing "x" or quantity and item names
            # e.g., "1 x Chicken Biryani", "2x Butter Naan", "Chicken Biryani x 1"
            passed_header = False
            for line in block:
                # If we see order id / number / date / status line, we know we are past the restaurant/location headers
                if any(k in line.lower() for k in ["order #", "order id", "order no", "order number", "order_id"]):
                    passed_header = True
                    continue
                    
                # Match dates
                if re.search(r'\b(mon|tue|wed|thu|fri|sat|sun)?\s*,?\s*\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}\s*,?\s*\d{4}\b', line, re.IGNORECASE):
                    passed_header = True
                    continue
                    
                if re.search(r'\b\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\b', line, re.IGNORECASE):
                    passed_header = True
                    continue
                
                # Ignore lines containing "total", "delivered", "order #", or location names
                if any(k in line.lower() for k in ["total", "paid", "bill", "order #", "delivered", "delivered on", "cancelled", "feedback", "rating", "track", "help"]):
                    if "delivered" in line.lower() or "cancelled" in line.lower():
                        passed_header = True
                    continue
                
                if not passed_header:
                    continue
                
                # Check if it has a quantity marker
                m_qty_first = re.match(r'^(\d+)\s*(?:x|\*|\-)\s*(.+)$', line, re.IGNORECASE)
                m_qty_last = re.match(r'^(.+)\s*(?:x|\*|\-)\s*(\d+)$', line, re.IGNORECASE)
                
                if m_qty_first:
                    qty = int(m_qty_first.group(1))
                    name = m_qty_first.group(2).strip()
                    # Clean trailing price if any: e.g. "Chicken Biryani - ₹300"
                    name = re.sub(r'\s*[-|–|—]?\s*(?:₹|rs\.?|rs)\s*\d+.*$', '', name, flags=re.IGNORECASE).strip()
                    if name:
                        items_list.append(OrderItem(name=name, quantity=qty))
                elif m_qty_last:
                    qty = int(m_qty_last.group(2))
                    name = m_qty_last.group(1).strip()
                    name = re.sub(r'\s*[-|–|—]?\s*(?:₹|rs\.?|rs)\s*\d+.*$', '', name, flags=re.IGNORECASE).strip()
                    if name:
                        items_list.append(OrderItem(name=name, quantity=qty))
                else:
                    # Line without quantity, check if it looks like an item (not a price or metadata)
                    # Length should be reasonable, and shouldn't be just numbers/symbols
                    if 3 < len(line) < 50 and not re.match(r'^(?:₹|rs|\d|\s|\.|\W)+$', line, re.I):
                        # Clean price
                        cleaned_item = re.sub(r'\s*[-|–|—]?\s*(?:₹|rs\.?|rs)\s*\d+.*$', '', line, flags=re.IGNORECASE).strip()
                        if cleaned_item and len(cleaned_item) > 3:
                            items_list.append(OrderItem(name=cleaned_item, quantity=1))
                            
            if not items_list:
                # Fallback: scan lines skipping first 2 lines and restaurant/location matches
                for idx, line in enumerate(block):
                    if idx < 2:
                        continue
                    if restaurant.lower() in line.lower() or any(x in line.lower() for x in ["koramangala", "indiranagar", "whitefield", "hsr", "road", "delivery", "status"]):
                        continue
                    if any(k in line.lower() for k in ["total", "paid", "bill", "order #", "delivered", "delivered on", "cancelled", "feedback", "rating", "track", "help"]):
                        continue
                    
                    m_qty_first = re.match(r'^(\d+)\s*(?:x|\*|\-)\s*(.+)$', line, re.IGNORECASE)
                    m_qty_last = re.match(r'^(.+)\s*(?:x|\*|\-)\s*(\d+)$', line, re.IGNORECASE)
                    
                    if m_qty_first:
                        qty = int(m_qty_first.group(1))
                        name = m_qty_first.group(2).strip()
                        name = re.sub(r'\s*[-|–|—]?\s*(?:₹|rs\.?|rs)\s*\d+.*$', '', name, flags=re.IGNORECASE).strip()
                        if name:
                            items_list.append(OrderItem(name=name, quantity=qty))
                    elif m_qty_last:
                        qty = int(m_qty_last.group(2))
                        name = m_qty_last.group(1).strip()
                        name = re.sub(r'\s*[-|–|—]?\s*(?:₹|rs\.?|rs)\s*\d+.*$', '', name, flags=re.IGNORECASE).strip()
                        if name:
                            items_list.append(OrderItem(name=name, quantity=qty))
                    else:
                        if 3 < len(line) < 50 and not re.match(r'^(?:₹|rs|\d|\s|\.|\W)+$', line, re.I):
                            cleaned_item = re.sub(r'\s*[-|–|—]?\s*(?:₹|rs\.?|rs)\s*\d+.*$', '', line, flags=re.IGNORECASE).strip()
                            if cleaned_item and len(cleaned_item) > 3:
                                items_list.append(OrderItem(name=cleaned_item, quantity=1))
                                
            if not items_list:
                items_list.append(OrderItem(name="Assorted Items", quantity=1))
                
            orders.append(ParsedOrder(
                order_id=order_id,
                source=source,
                restaurant_name=restaurant,
                order_date=parse_date(date_str),
                order_time=parse_time(date_str),
                order_total=total,
                items=items_list
            ))
            
        except Exception as e:
            print(f"Error parsing raw text block {block_idx}: {e}")
            continue
            
    return orders
