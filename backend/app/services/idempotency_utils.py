import hashlib
from typing import List, Dict, Any
from datetime import datetime

def compute_content_hash(text: str) -> str:
    if not text:
        return ""
    normalized = "".join(text.split()).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def normalize_items(items_list: list, is_db_items: bool = False) -> List[tuple]:
    """
    Normalizes and sorts list of items to (item_name_lower, quantity) tuples
    to ensure order-independent comparisons.
    """
    if not items_list:
        return []
    normalized = []
    for it in items_list:
        if is_db_items:
            name = it.get("item_name") or ""
        else:
            name = it.get("name") or it.get("item_name") or ""
        qty = it.get("quantity") or 1
        normalized.append((name.strip().lower(), int(qty)))
    return sorted(normalized)

def is_payload_identical(old_order: Dict[str, Any], new_order: Dict[str, Any]) -> bool:
    """
    Compares restaurant_name, ordered_at (date/time), total_amount, and items list.
    """
    # 1. Compare Restaurant Name
    old_rest = str(old_order.get("restaurant_name") or "").strip().lower()
    new_rest = str(new_order.get("restaurant_name") or "").strip().lower()
    if old_rest != new_rest:
        return False

    # 2. Compare Date and Time (ordered_at)
    old_at = old_order.get("ordered_at")
    new_at = new_order.get("ordered_at")
    
    # Try to parse string datetimes if not already parsed
    def parse_dt(dt_val):
        if not dt_val:
            return None
        if isinstance(dt_val, datetime):
            return dt_val
        try:
            # Strip timezone info or trailing Z for simpler comparison
            dt_str = str(dt_val).replace("Z", "+00:00")
            return datetime.fromisoformat(dt_str)
        except Exception:
            return None

    old_dt = parse_dt(old_at)
    new_dt = parse_dt(new_at)
    
    if (old_dt is None) != (new_dt is None):
        return False
    if old_dt and new_dt:
        # Check if timestamps match within 60 seconds tolerance
        if abs((old_dt - new_dt).total_seconds()) > 60:
            return False

    # 3. Compare Total Amount
    try:
        old_total = float(old_order.get("total_amount") or old_order.get("subtotal") or 0)
        new_total = float(new_order.get("total_amount") or new_order.get("subtotal") or 0)
    except Exception:
        return False
    if abs(old_total - new_total) > 0.01:
        return False

    # 4. Compare Items
    # Old items from DB nested as 'order_items'
    old_items_list = old_order.get("order_items") or old_order.get("items") or []
    new_items_list = new_order.get("items") or new_order.get("order_items") or []
    
    # Detect dynamically if old list has DB-style fields
    is_old_db = len(old_items_list) > 0 and ("item_name" in old_items_list[0])
    is_new_db = len(new_items_list) > 0 and ("item_name" in new_items_list[0])

    old_norm = normalize_items(old_items_list, is_db_items=is_old_db)
    new_norm = normalize_items(new_items_list, is_db_items=is_new_db)

    return old_norm == new_norm

def compute_order_fingerprint(order_data: Dict[str, Any]) -> str:
    """
    Computes a SHA-256 fingerprint for orders missing a real order number.
    Formula: SHA256(user_id + platform + restaurant_name + order_date + order_time + order_total + normalized_items)
    """
    user_id = str(order_data.get("user_id") or "").strip()
    platform = str(order_data.get("platform") or "").strip().lower()
    rest_name = str(order_data.get("restaurant_name") or "").strip().lower()
    
    # Extract date/time components
    ordered_at_val = order_data.get("ordered_at") or ""
    # Normalize ordered_at string
    ordered_at_str = str(ordered_at_val).strip()

    total = str(float(order_data.get("total_amount") or 0))
    
    items = order_data.get("items") or order_data.get("order_items") or []
    is_db = len(items) > 0 and ("item_name" in items[0])
    norm_items = normalize_items(items, is_db_items=is_db)
    items_str = ",".join(f"{name}:{qty}" for name, qty in norm_items)
    
    fingerprint_input = f"{user_id}|{platform}|{rest_name}|{ordered_at_str}|{total}|{items_str}"
    return hashlib.sha256(fingerprint_input.encode("utf-8")).hexdigest()
