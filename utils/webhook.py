from typing import Optional


def parse_webhook_data(data: Optional[dict]) -> Optional[dict]:
    """Parse and validate incoming webhook JSON payload.

    Returns a dict with symbol, price, and message fields, or None if data is invalid.
    """
    if not data:
        return None

    return {
        "symbol": data.get("ticker", "Unknown"),
        "price": data.get("close", "Unknown"),
        "message": data.get("message", "FVG Alert!"),
    }


def format_alert_message(symbol: str, price: str, message: str) -> str:
    """Format an FVG alert into a human-readable Telegram message."""
    return (
        f"\U0001f6a8 FVG Alert!\n"
        f"\U0001f4ca Symbol: {symbol}\n"
        f"\U0001f4b0 Price: {price}\n"
        f"\U0001f4e2 {message}"
    )
