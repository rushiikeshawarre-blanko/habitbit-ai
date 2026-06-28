# Base Parser class defining interface for platform-specific email parsers

class BaseParser:
    def can_parse(self, platform: str) -> bool:
        """
        Check if this parser can parse emails from the given platform.
        """
        raise NotImplementedError("Subclasses must implement can_parse method")

    def parse(self, html_content: str) -> dict:
        """
        Parse raw HTML content and return a structured dictionary containing:
        - restaurant_name (str)
        - order_id (str)
        - order_date (str, optional/nullable)
        - items (list of dict with name, quantity, price)
        - subtotal (float)
        - taxes (float)
        - delivery_fee (float)
        - discount (float)
        - grand_total (float)
        """
        raise NotImplementedError("Subclasses must implement parse method")
