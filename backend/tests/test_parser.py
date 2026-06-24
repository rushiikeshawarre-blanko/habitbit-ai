import pytest
from app.services.parser import parse_raw_text, parse_date, parse_time

def test_parse_date():
    assert parse_date("2026-06-21") == "2026-06-21"
    assert parse_date("Sun, Jun 21, 2026, 09:12 PM") == "2026-06-21"
    assert parse_date("21 Jun 2026") == "2026-06-21"
    assert parse_date("21-Jun-2026") == "2026-06-21"

def test_parse_time():
    assert parse_time("Sun, Jun 21, 2026, 09:12 PM") == "21:12"
    assert parse_time("21 Jun 2026 at 8:30 PM") == "20:30"
    assert parse_time("2026-06-21 14:35:00") == "14:35"
    assert parse_time("12:00") == "12:00"

def test_parse_raw_text_swiggy():
    raw_swiggy_text = """
    Empire Restaurant
    Indiranagar
    ORDER #153925010291 | Sun, Jun 14, 2026, 09:12 PM
    Delivered
    1 x Ghee Rice with Chicken Kabab - ₹280.00
    1 x Kalmi Kabab (2 Pcs) - ₹190.00
    Total paid: ₹470.00
    """
    orders = parse_raw_text(raw_swiggy_text)
    assert len(orders) == 1
    order = orders[0]
    assert order.restaurant_name == "Empire Restaurant"
    assert order.order_total == 470.0
    assert order.order_time == "21:12"
    assert len(order.items) == 2
    assert order.items[0].name == "Ghee Rice with Chicken Kabab"
    assert order.items[0].quantity == 1
    assert order.items[1].name == "Kalmi Kabab (2 Pcs)"

def test_parse_raw_text_zomato():
    raw_zomato_text = """
    Meghana Foods
    Koramangala
    Order #4829103958
    21 Jun 2026 at 8:30 PM
    1 x Chicken Boneless Biryani - ₹330
    Total Bill: ₹330
    Delivered
    """
    orders = parse_raw_text(raw_zomato_text)
    assert len(orders) == 1
    order = orders[0]
    assert order.restaurant_name == "Meghana Foods"
    assert order.order_total == 330.0
    assert order.order_time == "20:30"
    assert len(order.items) == 1
    assert order.items[0].name == "Chicken Boneless Biryani"
