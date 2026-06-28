import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
from datetime import datetime

# Set env vars before importing config to avoid Pydantic initialization issues
with patch.dict("os.environ", {
    "SUPABASE_URL": "https://izsxolpowljhnzwgujkt.supabase.co",
    "SUPABASE_ANON_KEY": "test_anon_key",
    "GOOGLE_CLIENT_ID": "test_client_id",
    "GOOGLE_CLIENT_SECRET": "test_client_secret"
}):
    from app.main import app
    from app.services.idempotency_utils import (
        is_payload_identical,
        compute_order_fingerprint,
        compute_content_hash,
        normalize_items
    )

client = TestClient(app)

def test_normalize_items():
    items = [{"name": "Chicken Curry", "quantity": 2}, {"name": "Naan", "quantity": 3}]
    norm = normalize_items(items)
    assert norm == [("chicken curry", 2), ("naan", 3)]

    # Out of order
    items_reversed = [{"name": "Naan", "quantity": 3}, {"name": "Chicken Curry", "quantity": 2}]
    assert normalize_items(items_reversed) == norm

def test_is_payload_identical():
    o1 = {
        "restaurant_name": "Biryani House",
        "ordered_at": "2026-06-29T10:00:00Z",
        "total_amount": 540.0,
        "items": [{"name": "Biryani", "quantity": 1}]
    }
    o2 = {
        "restaurant_name": " Biryani House ",
        "ordered_at": "2026-06-29T10:00:15Z", # matching with timezone/sec tolerance
        "total_amount": 540.0,
        "items": [{"name": "Biryani", "quantity": 1}]
    }
    assert is_payload_identical(o1, o2) is True

    # Differing restaurant name
    o3 = o2.copy()
    o3["restaurant_name"] = "Pizza Hut"
    assert is_payload_identical(o1, o3) is False

def test_fallback_fingerprint():
    payload = {
        "user_id": "user-uuid-1",
        "platform": "Swiggy",
        "restaurant_name": "Burger Joint",
        "ordered_at": "2026-06-29T12:00:00Z",
        "total_amount": 250.0,
        "items": [{"name": "Cheese Burger", "quantity": 1}]
    }
    fp1 = compute_order_fingerprint(payload)
    
    payload_dup = payload.copy()
    fp2 = compute_order_fingerprint(payload_dup)
    
    assert fp1 == fp2
    assert len(fp1) == 64 # SHA-256 hex string length

@patch("app.services.supabase_client.SupabaseClient.get_user_by_email")
@patch("app.services.supabase_client.SupabaseClient.get_fetched_order_emails")
@patch("app.services.supabase_client.SupabaseClient.get_orders")
@patch("app.services.supabase_client.SupabaseClient.save_order")
@patch("app.services.supabase_client.SupabaseClient.save_order_items")
@patch("app.services.order_parser_service.OrderParserService.parse_email_content")
def test_parse_orders_regression(mock_parse_content, mock_save_items, mock_save_order, mock_get_orders, mock_get_emails, mock_get_user):
    """
    Verify different duplicate scenarios in the parse-orders endpoint.
    """
    mock_get_user.return_value = {"id": "user-uuid-1", "email": "test@example.com"}
    
    # Mocking Swiggy HTML email
    mock_get_emails.return_value = [
        {
            "gmail_message_id": "msg-1",
            "source": "swiggy",
            "html_body": "Swiggy order #12345 total 350.0 from Pizza Town. Items: Margeritha Pizza x1",
            "received_at": "2026-06-29T10:00:00Z"
        },
        {
            "gmail_message_id": "msg-2", # same order from forwarded or reminder email
            "source": "swiggy",
            "html_body": "Swiggy order #12345 total 350.0 from Pizza Town. Items: Margeritha Pizza x1",
            "received_at": "2026-06-29T10:00:00Z"
        }
    ]
    
    # Mock successful parse output
    mock_parse_content.return_value = {
        "parsed": True,
        "restaurant_name": "Pizza Town",
        "order_number": "12345",
        "ordered_at": "2026-06-29T10:00:00Z",
        "total_amount": 350.0,
        "subtotal": 300.0,
        "taxes": 20.0,
        "delivery_fee": 30.0,
        "discount": 0.0,
        "items": [{"name": "Margeritha Pizza", "quantity": 1, "price": 300.0}]
    }
    
    # 1. No existing orders in DB
    mock_get_orders.return_value = []
    mock_save_order.return_value = {"id": "order-1"}
    
    # Run endpoint
    resp = client.post("/api/gmail/parse-orders", headers={"X-User-Email": "test@example.com"})
    assert resp.status_code == 200
    data = resp.json()
    
    # First email is parsed and saved; Second email has same (user_id, platform, order_number) seen in batch, so it's skipped.
    assert data["orders_parsed"] == 1
    assert data["skipped_duplicate_batch"] == 1

@patch("app.services.supabase_client.SupabaseClient.get_orders")
@patch("httpx.AsyncClient.get")
@patch("httpx.AsyncClient.delete")
@pytest.mark.anyio
async def test_cleanup_duplicates_regression(mock_delete, mock_get_user_http, mock_get_orders):
    """
    Verify historical cleanup correctly deletes identical duplicates and reports conflicts.
    """
    # Mock user retrieval
    mock_get_user_http.return_value = MagicMock(
        status_code=200,
        text='[{"id": "user-uuid-1", "email": "test@example.com"}]',
        json=lambda: [{"id": "user-uuid-1", "email": "test@example.com"}]
    )
    
    # Mock database containing duplicate records
    mock_get_orders.return_value = [
        {
            "id": "ord-1",
            "platform": "swiggy",
            "order_number": "1001",
            "restaurant_name": "Pizza Town",
            "ordered_at": "2026-06-29T10:00:00Z",
            "total_amount": 350.0,
            "order_items": [{"item_name": "Pizza", "quantity": 1}]
        },
        {
            "id": "ord-2", # identical duplicate
            "platform": "swiggy",
            "order_number": "1001",
            "restaurant_name": "Pizza Town",
            "ordered_at": "2026-06-29T10:00:00Z",
            "total_amount": 350.0,
            "order_items": [{"item_name": "Pizza", "quantity": 1}]
        },
        {
            "id": "ord-3",
            "platform": "zomato",
            "order_number": "1002",
            "restaurant_name": "Biryani Joint",
            "ordered_at": "2026-06-29T11:00:00Z",
            "total_amount": 400.0,
            "order_items": [{"item_name": "Biryani", "quantity": 1}]
        },
        {
            "id": "ord-4", # conflicting duplicate (different restaurant!)
            "platform": "zomato",
            "order_number": "1002",
            "restaurant_name": "Burger Joint",
            "ordered_at": "2026-06-29T11:00:00Z",
            "total_amount": 400.0,
            "order_items": [{"item_name": "Biryani", "quantity": 1}]
        }
    ]
    
    mock_delete.return_value = MagicMock(status_code=204)
    
    from scripts.cleanup_duplicates import run_cleanup
    data = await run_cleanup(execute=True, user_email="test@example.com")
    
    # 2 groups found
    assert data["duplicate_groups_found"] == 2
    # ord-2 is identical to ord-1, so it is deleted (rows_removed = 1)
    assert data["rows_removed"] == 1
    # ord-4 has conflict with ord-3, so it is not deleted and reported under conflicts
    assert len(data["conflicts"]) == 1
    assert data["conflicts"][0]["order_number"] == "1002"
    assert any("restaurant" in d for d in data["conflicts"][0]["differences"])

@pytest.mark.anyio
async def test_cleanup_duplicates_invalid_config():
    """
    Verify that run_cleanup raises a ValueError if settings.SUPABASE_URL is invalid or missing.
    """
    from scripts.cleanup_duplicates import run_cleanup
    from app.core.config import settings
    
    # Temporarily set SUPABASE_URL to empty
    original_url = settings.SUPABASE_URL
    try:
        settings.SUPABASE_URL = ""
        with pytest.raises(ValueError, match="SUPABASE_URL must be a valid HTTP or HTTPS URL."):
            await run_cleanup(execute=False)
            
        settings.SUPABASE_URL = "ftp://invalid-url.com"
        with pytest.raises(ValueError, match="SUPABASE_URL must be a valid HTTP or HTTPS URL."):
            await run_cleanup(execute=False)
    finally:
        settings.SUPABASE_URL = original_url
