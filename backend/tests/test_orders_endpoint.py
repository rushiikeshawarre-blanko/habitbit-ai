import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.mark.anyio
async def test_get_orders_enriched_classifications():
    """
    Test that GET /orders endpoint batch fetches classifications, attaches them correctly,
    gracefully handles missing ones with null, and maintains contract backward compatibility.
    """
    mock_user = {"id": "user-123", "email": "test@habitbite.com"}
    
    mock_orders = [
        {
            "id": "order-1",
            "order_number": "SW-101",
            "platform": "Swiggy",
            "restaurant_name": "Leon Grill",
            "total_amount": 640.00,
            "ordered_at": "2026-06-28T12:00:00Z",
            "parsed": True,
            "order_items": [
                {"item_name": "Chicken Shawarma", "quantity": 1, "item_price": 320.00},
                {"item_name": "Chicken & Chips", "quantity": 1, "item_price": 320.00}
            ]
        },
        {
            "id": "order-2",
            "order_number": "SW-102",
            "platform": "Swiggy",
            "restaurant_name": "Leon Grill",
            "total_amount": 320.00,
            "ordered_at": "2026-06-28T13:00:00Z",
            "parsed": True,
            "order_items": [
                # Duplicate name to test that duplicate names are de-duplicated before batch lookup
                {"item_name": "Chicken Shawarma", "quantity": 1, "item_price": 320.00}
            ]
        }
    ]
    
    mock_classifications = {
        "Chicken Shawarma": {
            "id": "c-1",
            "normalized_food_name": "Chicken Shawarma",
            "health_category": "Moderately Healthy",
            "health_score": 54,
            "food_group": "Wraps",
            "dietary_tags": ["High Protein"],
            "knowledge_confidence": 0.95,
            "protein_level": "High",
            "processing_level": "Minimal"
        }
        # "Chicken & Chips" is intentionally omitted to simulate a classification miss
    }

    # Patch the SupabaseClient methods
    with patch("app.services.supabase_client.SupabaseClient") as MockSupabaseClient:
        instance = MockSupabaseClient.return_value
        instance.get_user_by_email = AsyncMock(return_value=mock_user)
        instance.get_orders = AsyncMock(return_value=mock_orders)
        
        # Batch resolver mock
        instance.get_food_classifications_batch = AsyncMock(return_value=mock_classifications)
        
        headers = {"X-User-Email": "test@habitbite.com"}
        response = client.get("/api/orders", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # 1. Assert existing contract holds (2 orders returned)
        assert len(data) == 2
        
        order_1 = data[0]
        assert order_1["restaurant_name"] == "Leon Grill"
        assert order_1["order_total"] == 640.00
        
        items_1 = order_1["items"]
        assert len(items_1) == 2
        
        # 2. Verify classification details are attached correctly
        shawarma_item = items_1[0]
        assert shawarma_item["name"] == "Chicken Shawarma"
        assert shawarma_item["classification"] is not None
        assert shawarma_item["classification"]["health_category"] == "Moderately Healthy"
        assert shawarma_item["classification"]["health_score"] == 54
        assert shawarma_item["classification"]["food_group"] == "Wraps"
        assert shawarma_item["classification"]["dietary_tags"] == ["High Protein"]
        assert shawarma_item["classification"]["knowledge_confidence"] == 0.95
        assert shawarma_item["classification"]["protein_level"] == "High"
        assert shawarma_item["classification"]["processing_level"] == "Minimal"
        
        # 3. Verify backward compatibility: categories is populated
        assert "Moderately Healthy" in shawarma_item["categories"]
        assert "Wraps" in shawarma_item["categories"]
        assert "High Protein" in shawarma_item["categories"]
        
        # 4. Verify classification status is Pending for unclassified items
        chips_item = items_1[1]
        assert chips_item["name"] == "Chicken & Chips"
        assert chips_item["classification"]["status"] == "Pending"
        assert chips_item["categories"] == []
        
        # 5. Verify no N+1 queries: get_food_classifications_batch is called exactly once
        instance.get_food_classifications_batch.assert_called_once()
        
        # 6. Verify duplicate food names only trigger one lookup in batch parameters
        called_args = instance.get_food_classifications_batch.call_args[0][0]
        # Unique normalized names for "Chicken Shawarma" and "Chicken & Chips"
        assert len(called_args) == 2
        assert "Chicken Shawarma" in called_args
        assert "Chicken & Chips" in called_args

@pytest.mark.anyio
async def test_backfill_food_knowledge():
    """
    Test POST /orders/backfill-knowledge route to verify it loads cache,
    skips up-to-date records, runs resolver on legacy records, and saves the updates.
    """
    mock_db_records = [
        # Legacy record: missing knowledge_version and food_group
        {
            "id": "c-1",
            "normalized_food_name": "Chicken Burger",
            "canonical_name": "Chicken Burger",
            "protein_level": "High",
            "fiber_level": "Low",
            "knowledge_version": None,
            "food_group": None
        },
        # Current version record: should be skipped
        {
            "id": "c-2",
            "normalized_food_name": "Mango Ice Cream",
            "canonical_name": "Mango Ice Cream",
            "knowledge_version": "v2.0",
            "food_group": "Ice Cream"
        }
    ]
    
    # We patch HTTPX mock client response to simulate Supabase get_food_classifications return value
    from unittest.mock import MagicMock
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = "OK"
    mock_response.json.return_value = mock_db_records
    
    with patch("httpx.AsyncClient.get", return_value=mock_response), \
         patch("app.services.supabase_client.SupabaseClient") as MockSupabaseClient:
         
        instance = MockSupabaseClient.return_value
        instance.url = "http://localhost:8000"
        instance.headers = {}
        instance.save_food_classifications_bulk = AsyncMock(return_value=[])
        
        response = client.post("/api/orders/backfill-knowledge")
        
        assert response.status_code == 200
        res_data = response.json()
        
        # Verify stats: 2 records total, 1 updated (c-1), 1 skipped (c-2), 0 failed
        assert res_data["total_records"] == 2
        assert res_data["updated"] == 1
        assert res_data["skipped"] == 1
        assert res_data["failed"] == 0
        
        # Verify bulk upsert was executed for c-1
        instance.save_food_classifications_bulk.assert_called_once()
        saved_payload = instance.save_food_classifications_bulk.call_args[0][0]
        assert len(saved_payload) == 1
        assert saved_payload[0]["id"] == "c-1"
        assert saved_payload[0]["raw_food_name"] == "Chicken Burger"
        assert saved_payload[0]["confidence_level"] == "High"
        assert saved_payload[0]["status"] == "Completed"
        assert saved_payload[0]["food_group"] == "Burgers"
        assert saved_payload[0]["knowledge_version"] == "v2.0"
        assert saved_payload[0]["knowledge_source"] == "Exact"
