import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock

# Set env vars before importing config to avoid Pydantic initialization issues
with patch.dict("os.environ", {
    "SUPABASE_URL": "https://izsxolpowljhnzwgujkt.supabase.co",
    "SUPABASE_ANON_KEY": "test_anon_key",
    "GOOGLE_CLIENT_ID": "test_client_id",
    "GOOGLE_CLIENT_SECRET": "test_client_secret"
}):
    from app.main import app
    from app.services.gmail_service import GmailService
    from app.services.supabase_client import SupabaseClient

client = TestClient(app)

@pytest.mark.anyio
async def test_gmail_service_validation():
    """
    Verify that validate_token returns True on valid access tokens and False on failed exchange.
    """
    with patch("httpx.AsyncClient.post") as mock_post:
        # Mock successful refresh
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"access_token": "new_access_token", "expires_in": 3600}
        mock_post.return_value = mock_response

        valid = await GmailService.validate_token("mock_refresh_token")
        assert valid is True

        # Mock failed refresh
        mock_response.status_code = 400
        mock_response.text = "invalid_grant"
        valid = await GmailService.validate_token("mock_refresh_token")
        assert valid is False

def test_gmail_status_unauthorized():
    """
    Verify that accessing endpoints without auth headers raises 422.
    """
    resp = client.get("/api/gmail/status")
    assert resp.status_code == 422

@patch("app.services.supabase_client.SupabaseClient.get_user_by_email")
@patch("app.services.supabase_client.SupabaseClient.get_gmail_token_by_user_id")
@patch("app.services.gmail_service.GmailService.validate_token")
def test_gmail_status_connected(mock_validate, mock_get_token, mock_get_user):
    """
    Verify status returns connected=True when database flag is True and token is valid.
    """
    mock_get_user.return_value = {"id": "user-uuid-123", "email": "test@example.com"}
    mock_get_token.return_value = {
        "refresh_token": "mock_refresh",
        "gmail_connected": True,
        "google_email": "test@gmail.com"
    }
    mock_validate.return_value = True

    resp = client.get("/api/gmail/status", headers={"X-User-Email": "test@example.com"})
    assert resp.status_code == 200
    assert resp.json() == {"connected": True}

@patch("app.services.supabase_client.SupabaseClient.get_user_by_email")
@patch("app.services.supabase_client.SupabaseClient.get_gmail_token_by_user_id")
def test_gmail_status_disconnected(mock_get_token, mock_get_user):
    """
    Verify status returns connected=False when database flag is False.
    """
    mock_get_user.return_value = {"id": "user-uuid-123", "email": "test@example.com"}
    mock_get_token.return_value = {
        "refresh_token": "mock_refresh",
        "gmail_connected": False,
        "google_email": "test@gmail.com"
    }

    resp = client.get("/api/gmail/status", headers={"X-User-Email": "test@example.com"})
    assert resp.status_code == 200
    assert resp.json() == {"connected": False}

@patch("app.services.supabase_client.SupabaseClient.get_user_by_email")
@patch("app.services.supabase_client.SupabaseClient.get_gmail_token_by_user_id")
@patch("app.services.gmail_service.GmailService.refresh_access_token")
@patch("httpx.AsyncClient.get")
def test_gmail_test_endpoint_success(mock_get_http, mock_refresh_token, mock_get_token, mock_get_user):
    """
    Verify that /api/gmail/test succeeds and retrieves user profile when token and refresh work.
    """
    mock_get_user.return_value = {"id": "user-uuid-123", "email": "test@example.com"}
    mock_get_token.return_value = {
        "refresh_token": "mock_refresh",
        "gmail_connected": True
    }
    mock_refresh_token.return_value = {"access_token": "mock_access_token"}
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"emailAddress": "test@gmail.com"}
    mock_get_http.return_value = mock_response

    resp = client.get("/api/gmail/test", headers={"X-User-Email": "test@example.com"})
    assert resp.status_code == 200
    assert resp.json() == {
        "success": True,
        "email": "test@gmail.com",
        "gmail_api_working": True
    }

@patch("app.services.supabase_client.SupabaseClient.get_user_by_email")
@patch("app.services.supabase_client.SupabaseClient.get_gmail_token_by_user_id")
@patch("app.services.gmail_service.GmailService.refresh_access_token")
@patch("httpx.AsyncClient.get")
def test_gmail_test_messages_endpoint_success(mock_get_http, mock_refresh_token, mock_get_token, mock_get_user):
    """
    Verify that /api/gmail/test-messages retrieves latest 5 message IDs and thread IDs.
    """
    mock_get_user.return_value = {"id": "user-uuid-123", "email": "test@example.com"}
    mock_get_token.return_value = {
        "refresh_token": "mock_refresh",
        "gmail_connected": True
    }
    mock_refresh_token.return_value = {"access_token": "mock_access_token"}
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "messages": [
            {"id": "msg1", "threadId": "thread1"},
            {"id": "msg2", "threadId": "thread2"}
        ]
    }
    mock_get_http.return_value = mock_response

    resp = client.get("/api/gmail/test-messages", headers={"X-User-Email": "test@example.com"})
    assert resp.status_code == 200
    assert resp.json() == [
        {"id": "msg1", "threadId": "thread1"},
        {"id": "msg2", "threadId": "thread2"}
    ]
