import pytest
from app.services.parsers.swiggy_parser import SwiggyParser
from app.services.parsers.zomato_parser import ZomatoParser
from app.services.order_parser_service import OrderParserService

def test_swiggy_layout_a_parsing():
    html = """
    <html>
      <body>
        <div>Order No:</div>
        <div>231083973887500</div>
        <div>Restaurant</div>
        <div>Shiv Shanghai Resturant - Koramangala</div>
        <div>Order placed at:</div>
        <div>Feb 26, 7:29 PM</div>
        <table>
          <thead>
            <tr>
              <th>Item Name</th>
              <th>Quantity</th>
              <th>Price</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Chicken Triple Fried Rice</td>
              <td>2</td>
              <td>₹ 390</td>
            </tr>
            <tr>
              <td>Kalmi Kabab (2 Pcs)</td>
              <td>1</td>
              <td>₹ 190</td>
            </tr>
            <tr>
              <td>Item Total:</td>
              <td>₹ 970.00</td>
            </tr>
            <tr>
              <td>Discount Applied:</td>
              <td>- ₹ 75.00</td>
            </tr>
            <tr>
              <td>Taxes:</td>
              <td>₹ 15.75</td>
            </tr>
            <tr>
              <td>Delivery Fee:</td>
              <td>₹ 30.00</td>
            </tr>
            <tr>
              <td>Order Total:</td>
              <td>₹ 940.75</td>
            </tr>
          </tbody>
        </table>
      </body>
    </html>
    """
    parser = SwiggyParser()
    res = parser.parse(html)
    assert res["restaurant_name"] == "Shiv Shanghai Resturant"
    assert res["order_id"] == "231083973887500"
    assert res["order_date"] == "Feb 26, 7:29 PM"
    assert len(res["items"]) == 2
    assert res["items"][0]["name"] == "Chicken Triple Fried Rice"
    assert res["items"][0]["quantity"] == 2
    assert res["items"][0]["price"] == 390.0
    assert res["subtotal"] == 970.0
    assert res["discount"] == 75.0
    assert res["taxes"] == 15.75
    assert res["delivery_fee"] == 30.0
    assert res["grand_total"] == 940.75

def test_swiggy_layout_b_parsing():
    html = """
    <html>
      <body>
        <div>ORDER JOURNEY</div>
        <div>Smoking Pizza & Cafe - HSR</div>
        <div>May 23, 4:46 PM</div>
        <div>Order ID:</div>
        <div>238504575622678</div>
        <div>BILL DETAILS</div>
        <div>10" Medium Spicy Chicken Pizza (6 Slices) x1</div>
        <div>₹580</div>
        <div>Platform fee with GST</div>
        <div>₹17.58</div>
        <div>Delivery Fee (FREE with Swiggy One)</div>
        <div>FREE</div>
        <div>Taxes</div>
        <div>₹29.00</div>
        <div>Paid Via Bank</div>
        <div>₹627.00</div>
        <div>Disclaimer</div>
      </body>
    </html>
    """
    parser = SwiggyParser()
    res = parser.parse(html)
    assert res["restaurant_name"] == "Smoking Pizza & Cafe"
    assert res["order_id"] == "238504575622678"
    assert len(res["items"]) == 1
    assert res["items"][0]["name"] == '10" Medium Spicy Chicken Pizza (6 Slices)'
    assert res["items"][0]["quantity"] == 1
    assert res["items"][0]["price"] == 580.0
    assert res["discount"] == 0.0
    assert res["taxes"] == 29.0
    assert res["delivery_fee"] == 0.0
    assert res["grand_total"] == 627.0

def test_zomato_parsing():
    html = """
    <html>
      <body>
        <div>Hi Rushikesh Aware,</div>
        <div>Thank you for ordering from Fatoush - Sanpada</div>
        <div>ORDER ID: 8021371646</div>
        <div>Delivered</div>
        <div>1 X Chicken Shawarma Platter</div>
        <div>Total paid - ₹427.08</div>
      </body>
    </html>
    """
    parser = ZomatoParser()
    res = parser.parse(html)
    assert res["restaurant_name"] == "Fatoush"
    assert res["order_id"] == "8021371646"
    assert len(res["items"]) == 1
    assert res["items"][0]["name"] == "Chicken Shawarma Platter"
    assert res["items"][0]["quantity"] == 1
    assert res["grand_total"] == 427.08

def test_validation_failures():
    parser_service = OrderParserService()
    
    # Missing restaurant name
    html_missing_rest = """
    <html>
      <body>
        <div>Order ID: 238504575622678</div>
        <div>BILL DETAILS</div>
        <div>Pizza x1</div>
        <div>₹580</div>
        <div>Paid Via Bank</div>
        <div>₹580.00</div>
      </body>
    </html>
    """
    res = parser_service.parse_email_content("swiggy", html_missing_rest, "2026-06-21T20:21:59Z")
    assert res["parsed"] is False
    assert "Restaurant name missing" in res["parse_error"]

    # Zero food items
    html_zero_items = """
    <html>
      <body>
        <div>ORDER JOURNEY</div>
        <div>Smoking Pizza</div>
        <div>Order ID: 238504575622678</div>
        <div>BILL DETAILS</div>
        <div>Paid Via Bank</div>
        <div>₹580.00</div>
      </body>
    </html>
    """
    res = parser_service.parse_email_content("swiggy", html_zero_items, "2026-06-21T20:21:59Z")
    assert res["parsed"] is False
    assert "Zero food items parsed" in res["parse_error"]

    # Grand total missing
    html_missing_total = """
    <html>
      <body>
        <div>ORDER JOURNEY</div>
        <div>Smoking Pizza</div>
        <div>Order ID: 238504575622678</div>
        <div>BILL DETAILS</div>
        <div>Pizza x1</div>
        <div>₹580</div>
      </body>
    </html>
    """
    res = parser_service.parse_email_content("swiggy", html_missing_total, "2026-06-21T20:21:59Z")
    assert res["parsed"] is False
    assert "Grand total missing or zero" in res["parse_error"]
