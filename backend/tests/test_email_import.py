import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

with patch.dict("os.environ", {
    "SUPABASE_URL": "https://izsxolpowljhnzwgujkt.supabase.co",
    "SUPABASE_ANON_KEY": "test_anon_key",
    "GOOGLE_CLIENT_ID": "test_client_id",
    "GOOGLE_CLIENT_SECRET": "test_client_secret"
}):
    from app.main import app
    from app.services.gmail_service import GmailService
    from app.services.email_import_service import EmailImportService
    from app.services.supabase_client import SupabaseClient

client = TestClient(app)

@pytest.mark.anyio
async def test_gmail_service_search_queries():
    """
    Verify search queries are formatted correctly for Swiggy and Zomato.
    """
    with patch("httpx.AsyncClient.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"messages": []}
        mock_get.return_value = mock_resp

        # Test Swiggy
        await GmailService.search_swiggy_emails("mock_token")
        mock_get.assert_called_with(
            "messages",
            params={"q": "newer_than:2y (from:swiggy.com OR subject:(Swiggy))"}
        )

        # Test Zomato
        await GmailService.search_zomato_emails("mock_token")
        mock_get.assert_called_with(
            "messages",
            params={"q": "newer_than:2y (from:zomato.com OR subject:(Zomato))"}
        )

@pytest.mark.anyio
@patch("app.services.supabase_client.SupabaseClient.get_gmail_token_by_user_id")
@patch("app.services.gmail_service.GmailService.refresh_access_token")
@patch("app.services.gmail_service.GmailService.search_swiggy_emails")
@patch("app.services.gmail_service.GmailService.search_zomato_emails")
@patch("app.services.gmail_service.GmailService.get_message_metadata")
@patch("app.services.supabase_client.SupabaseClient.save_order_emails_bulk")
async def test_email_import_service_success(
    mock_save_bulk, mock_get_metadata, mock_search_zomato, mock_search_swiggy, mock_refresh_token, mock_get_token
):
    """
    Verify complete flow of EmailImportService, including internalDate parsing and bulk saving.
    """
    mock_get_token.return_value = {
        "refresh_token": "mock_refresh",
        "gmail_connected": True
    }
    mock_refresh_token.return_value = {"access_token": "mock_access"}
    mock_search_swiggy.return_value = {"messages": [{"id": "swiggy_msg_1", "threadId": "th1"}]}
    mock_search_zomato.return_value = {"messages": [{"id": "zomato_msg_1", "threadId": "th2"}]}
    
    # Return metadata with internalDate (epoch in ms)
    # 1782058919000 corresponds to 2026-06-21T20:21:59+00:00
    mock_get_metadata.side_effect = [
        {
            "id": "swiggy_msg_1",
            "threadId": "th1",
            "labelIds": ["INBOX"],
            "snippet": "Swiggy snippet",
            "internalDate": "1782058919000",
            "payload": {
                "headers": [
                    {"name": "From", "value": "Swiggy <no-reply@swiggy.com>"},
                    {"name": "Subject", "value": "Your Swiggy order receipt"}
                ]
            }
        },
        {
            "id": "zomato_msg_1",
            "threadId": "th2",
            "labelIds": ["INBOX"],
            "snippet": "Zomato snippet",
            "internalDate": "1782058919000",
            "payload": {
                "headers": [
                    {"name": "From", "value": "Zomato <no-reply@zomato.com>"},
                    {"name": "Subject", "value": "Your Zomato order from Pizza Hut"}
                ]
            }
        }
    ]

    stats = await EmailImportService.import_all_order_emails("user-uuid-123")
    
    assert stats == {
        "swiggy_found": 1,
        "zomato_found": 1,
        "orders_restaurant": 2,
        "orders_grocery": 0,
        "orders_cancelled": 0,
        "orders_payment_only": 0,
        "memberships": 0,
        "promotions": 0
    }
    
    # Assert save bulk was called with correctly structured metadata
    assert mock_save_bulk.call_count == 2
    saved_swiggy_list = mock_save_bulk.call_args_list[0][0][0]
    assert len(saved_swiggy_list) == 1
    assert saved_swiggy_list[0]["source"] == "swiggy"
    assert saved_swiggy_list[0]["gmail_message_id"] == "swiggy_msg_1"
    assert saved_swiggy_list[0]["received_at"] == "2026-06-21T16:21:59+00:00"  # Verify UTC conversion

def test_api_unauthorized_imports():
    """
    Verify GET and POST endpoints return 422 if X-User-Email header is missing.
    """
    resp_post = client.post("/api/gmail/import-orders")
    assert resp_post.status_code == 422

    resp_get = client.get("/api/gmail/order-emails")
    assert resp_get.status_code == 422

@patch("app.services.supabase_client.SupabaseClient.get_user_by_email")
@patch("app.services.email_import_service.EmailImportService.import_all_order_emails")
def test_api_import_orders_success(mock_import_all, mock_get_user):
    """
    Verify POST /api/gmail/import-orders endpoint success path.
    """
    mock_get_user.return_value = {"id": "user-uuid-123", "email": "test@example.com"}
    mock_import_all.return_value = {
        "swiggy_found": 5,
        "zomato_found": 3,
        "orders_restaurant": 8,
        "orders_grocery": 0,
        "orders_cancelled": 0,
        "orders_payment_only": 0,
        "memberships": 0,
        "promotions": 0
    }

    resp = client.post("/api/gmail/import-orders", headers={"X-User-Email": "test@example.com"})
    assert resp.status_code == 200
    assert resp.json() == {
        "success": True,
        "swiggy_found": 5,
        "zomato_found": 3,
        "orders_restaurant": 8,
        "orders_grocery": 0,
        "orders_cancelled": 0,
        "orders_payment_only": 0,
        "memberships": 0,
        "promotions": 0
    }

@patch("app.services.supabase_client.SupabaseClient.get_user_by_email")
@patch("app.services.supabase_client.SupabaseClient.get_order_emails")
def test_api_get_order_emails_success(mock_get_order_emails, mock_get_user):
    """
    Verify GET /api/gmail/order-emails endpoint success path.
    """
    mock_get_user.return_value = {"id": "user-uuid-123", "email": "test@example.com"}
    mock_get_order_emails.return_value = [
        {
            "id": "db-uuid-1",
            "source": "swiggy",
            "subject": "Your order",
            "received_at": "2026-06-21T20:21:59+00:00",
            "gmail_message_id": "swiggy_msg_1"
        }
    ]

    resp = client.get("/api/gmail/order-emails", headers={"X-User-Email": "test@example.com"})
    assert resp.status_code == 200
    assert resp.json() == [
        {
            "id": "db-uuid-1",
            "source": "swiggy",
            "subject": "Your order",
            "received_at": "2026-06-21T20:21:59+00:00",
            "gmail_message_id": "swiggy_msg_1"
        }
    ]

def test_email_classification():
    """
    Verify EmailImportService.classify_email accurately categorizes Swiggy and Zomato subjects/snippets.
    """
    # 1. Valid Swiggy restaurant order
    assert EmailImportService.classify_email("swiggy", "Your Swiggy order was successfully delivered", "Delivered from Smoking Pizza") == "ORDER_RESTAURANT"
    assert EmailImportService.classify_email("swiggy", "Your Swiggy Gourmet order was delivered superfast", "Gourmet meal from Truffles") == "ORDER_RESTAURANT"

    # 2. Valid Zomato restaurant order
    assert EmailImportService.classify_email("zomato", "Your Zomato order from Burger King", "Thank you for ordering") == "ORDER_RESTAURANT"
    assert EmailImportService.classify_email("zomato", "Your Zomato order from Fatoush", "Order ID: 7626371090") == "ORDER_RESTAURANT"

    # 3. Swiggy cancelled order
    assert EmailImportService.classify_email("swiggy", "Your Swiggy order no. #12345 has been cancelled", "Order cancellation details") == "ORDER_CANCELLED"
    assert EmailImportService.classify_email("zomato", "Refund initiated for cancelled order #482910", "Your refund is processing") == "ORDER_CANCELLED"

    # 4. Swiggy Instamart order
    assert EmailImportService.classify_email("swiggy", "Your Swiggy Instamart order was successfully delivered", "Grocery delivery details") == "ORDER_GROCERY"

    # 5. Zomato Pay receipt
    assert EmailImportService.classify_email("zomato", "Your bill payment at Communion Cafe", "Zomato Pay confirmation") == "ORDER_PAYMENT_ONLY"

    # 6. Swiggy One membership
    assert EmailImportService.classify_email("swiggy", "Your Swiggy One membership renewal", "Enjoy free delivery benefits") == "MEMBERSHIP"

    # 7. Zomato Gold membership
    assert EmailImportService.classify_email("zomato", "Your Zomato Gold has been renewed successfully for 3 months!", "Welcome to Zomato Gold benefits") == "MEMBERSHIP"

    # 8. Promotional / Marketing
    assert EmailImportService.classify_email("zomato", "Exclusive discount offer on Zomato", "Flat 50% off on your next order") == "PROMOTIONAL"
    assert EmailImportService.classify_email("swiggy", "Earn points on Swiggy", "Linking your loyalty card") == "PROMOTIONAL"
