import pytest
from app.services.parser import ParsedOrder, OrderItem
from app.services.ai_analyzer import compute_order_analytics

def test_compute_order_analytics():
    # Salad and Buttermilk are classified as "healthy"
    # Margherita Pizza is classified as "fast_food" & "junk_food"
    # Coke is classified as "sugary_beverage"
    mock_orders = [
        ParsedOrder(
            order_id="1",
            source="Swiggy",
            restaurant_name="Salad Company",
            order_date="2026-06-21",
            order_time="12:30",
            order_total=300.0,
            items=[
                OrderItem(name="Caesar Salad", quantity=1),
                OrderItem(name="Buttermilk", quantity=1)
            ]
        ),
        ParsedOrder(
            order_id="2",
            source="Zomato",
            restaurant_name="Pizza Hut",
            order_date="2026-06-20",
            order_time="22:15", # Late night
            order_total=600.0,
            items=[
                OrderItem(name="Margherita Pizza", quantity=1),
                OrderItem(name="Coke", quantity=1)
            ]
        )
    ]
    
    analytics = compute_order_analytics(mock_orders)
    
    assert analytics["total_spend"] == 900.0
    assert analytics["total_orders"] == 2
    assert analytics["avg_order_value"] == 450.0
    
    # Assert health score is computed and bounded
    assert 0 <= analytics["health_score"] <= 100
    
    # Assert protein score is computed
    assert 0 <= analytics["protein_score"] <= 100
    
    # Assert explainability factors are present
    assert "health_score_breakdown" in analytics
    assert len(analytics["health_score_breakdown"]["positive_factors"]) > 0
    assert len(analytics["health_score_breakdown"]["negative_factors"]) > 0
    
    # Assert late night percentage (order 2 is late night -> 50%)
    assert analytics["late_night_percentage"] == 50.0
    
    # Verify no calorie or macro details in orders list items
    for o in analytics["orders_list"]:
        assert "calories" not in o
        assert "macronutrients" not in o
        for item in o["items"]:
            assert "categories" in item
            assert "est_calories" not in item
            assert "macronutrients" not in item
