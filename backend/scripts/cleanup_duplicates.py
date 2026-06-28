#!/usr/bin/env python
import sys
import os
import argparse
import asyncio
import logging
from typing import Optional, List, Dict, Any

# Ensure app is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.supabase_client import SupabaseClient
from app.services.idempotency_utils import is_payload_identical, normalize_items

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

async def run_cleanup(execute: bool, user_email: Optional[str] = None) -> Dict[str, Any]:
    """
    Scans database orders for duplicates based on (user_id, platform, order_number).
    
    Dry-run mode (execute=False) outputs validation reports of duplicate groups.
    Execute mode (execute=True) deletes verified identical duplicate records, keeping the oldest.
    Conflicting duplicates are never deleted and are always reported for manual review.
    """
    from app.core.config import settings
    url = settings.SUPABASE_URL
    if not url or not (url.startswith("http://") or url.startswith("https://")):
        raise ValueError("SUPABASE_URL must be a valid HTTP or HTTPS URL.")
        
    key = settings.SUPABASE_SERVICE_ROLE_KEY
    if not key:
        raise ValueError("SUPABASE_SERVICE_ROLE_KEY is required and cannot be empty.")
        
    supabase_client = SupabaseClient()
    
    # 1. Fetch Users
    import httpx
    async with httpx.AsyncClient() as client:
        if user_email:
            resp = await client.get(
                f"{supabase_client.url}/rest/v1/users?email=eq.{user_email}",
                headers=supabase_client.headers
            )
        else:
            resp = await client.get(
                f"{supabase_client.url}/rest/v1/users",
                headers=supabase_client.headers
            )
        resp.raise_for_status()
        users = resp.json() if resp.text.strip() else []
        
    summary = {
        "duplicate_groups_found": 0,
        "rows_removed": 0,
        "identical_duplicates": [],
        "conflicts": []
    }
    
    for u in users:
        orders = await supabase_client.get_orders(u["id"])
        
        # Group by platform + order_number
        groups = {}
        for o in orders:
            onum = o.get("order_number")
            if not onum:
                continue
            key = (str(o.get("platform") or "").capitalize(), str(onum).strip().lower())
            groups.setdefault(key, []).append(o)
            
        for key, group_orders in groups.items():
            if len(group_orders) > 1:
                summary["duplicate_groups_found"] += 1
                
                # Sort by ordered_at ascending to identify the oldest record (first item)
                sorted_orders = sorted(
                    group_orders,
                    key=lambda x: (x.get("ordered_at") or "", x.get("created_at") or "")
                )
                
                oldest = sorted_orders[0]
                remaining = sorted_orders[1:]
                
                # Check for identical duplicate vs conflicts
                all_identical = True
                diffs_report = []
                
                for other in remaining:
                    if is_payload_identical(oldest, other):
                        # Identical payload
                        summary["identical_duplicates"].append({
                            "user_email": u["email"],
                            "order_number": key[1],
                            "platform": key[0],
                            "restaurant": oldest.get("restaurant_name"),
                            "keep_id": oldest["id"],
                            "delete_id": other["id"]
                        })
                    else:
                        all_identical = False
                        
                        # Extract exact differences
                        diffs = []
                        # Compare restaurant
                        old_rest = oldest.get("restaurant_name") or ""
                        other_rest = other.get("restaurant_name") or ""
                        if old_rest.strip().lower() != other_rest.strip().lower():
                            diffs.append(f"restaurant: {old_rest} → {other_rest}")
                        
                        # Compare total
                        old_tot = float(oldest.get("total_amount") or oldest.get("subtotal") or 0)
                        other_tot = float(other.get("total_amount") or other.get("subtotal") or 0)
                        if abs(old_tot - other_tot) > 0.01:
                            diffs.append(f"order_total: {old_tot} → {other_tot}")
                            
                        # Compare items
                        old_items = oldest.get("order_items") or oldest.get("items") or []
                        other_items = other.get("order_items") or other.get("items") or []
                        is_old_db = len(old_items) > 0 and ("item_name" in old_items[0])
                        is_other_db = len(other_items) > 0 and ("item_name" in other_items[0])
                        old_norm = normalize_items(old_items, is_db_items=is_old_db)
                        other_norm = normalize_items(other_items, is_db_items=is_other_db)
                        
                        if old_norm != other_norm:
                            added = set(other_norm) - set(old_norm)
                            removed = set(old_norm) - set(other_norm)
                            for name, qty in added:
                                diffs.append(f"items: + {name} x{qty}")
                            for name, qty in removed:
                                diffs.append(f"items: - {name} x{qty}")
                                
                        summary["conflicts"].append({
                            "user_email": u["email"],
                            "order_number": key[1],
                            "keep_id": oldest["id"],
                            "conflict_id": other["id"],
                            "differences": diffs if diffs else ["payload structural layout discrepancy"]
                        })
                
                # Delete verified identical duplicates if execute is requested
                if all_identical and execute:
                    async with httpx.AsyncClient() as http_client:
                        for dup in remaining:
                            del_resp = await http_client.delete(
                                f"{supabase_client.url}/rest/v1/orders?id=eq.{dup['id']}",
                                headers=supabase_client.headers
                            )
                            if del_resp.status_code in [200, 204]:
                                summary["rows_removed"] += 1
                            else:
                                logger.error(f"Failed to delete duplicate order {dup['id']}: {del_resp.text}")
                                
    return summary

def main():
    parser = argparse.ArgumentParser(description="Clean duplicate HabitBite orders from the database safely.")
    parser.add_argument("--execute", action="store_true", help="Execute the deletion of confirmed identical duplicates.")
    parser.add_argument("--user-email", type=str, help="Clean duplicates only for a specific user email.")
    args = parser.parse_args()
    
    res = asyncio.run(run_cleanup(execute=args.execute, user_email=args.user_email))
    
    print(f"\nDuplicate Groups Found: {res['duplicate_groups_found']}")
    
    if res["identical_duplicates"]:
        print("\nIdentical Duplicates Report:")
        print("============================")
        for i, dup in enumerate(res["identical_duplicates"], start=1):
            print(f"Group {i}")
            print("--------")
            print(f"User: {dup['user_email']}")
            print(f"Order Number: {dup['order_number']}")
            print(f"Platform: {dup['platform']}")
            print(f"Restaurant: {dup['restaurant']}")
            print(f"Keep ID: {dup['keep_id']}")
            if args.execute:
                print(f"Deleted ID: {dup['delete_id']}")
            else:
                print(f"Would Delete ID: {dup['delete_id']}")
            print("Reason: Identical payload\n")
            
    if res["conflicts"]:
        print("\nConflicts Report (Manual Review Required):")
        print("==========================================")
        for conf in res["conflicts"]:
            print("Conflict Detected")
            print(f"Order Number: {conf['order_number']}")
            print(f"Existing Record: ID: {conf['keep_id']}")
            print(f"Incoming Record: ID: {conf['conflict_id']}")
            print("Differences:")
            # If no differences listed but it failed identity check, default to restaurant unchanged
            has_rest_change = any("restaurant:" in d for d in conf["differences"])
            if not has_rest_change:
                print("  restaurant: unchanged")
            for diff in conf["differences"]:
                print(f"  {diff}")
            print()
            
    print("Cleanup Summary:")
    print("----------------")
    print(f"Total rows deleted: {res['rows_removed'] if args.execute else 0}")
    print(f"Status: {'COMPLETED' if args.execute else 'DRY RUN'}")

if __name__ == "__main__":
    main()
