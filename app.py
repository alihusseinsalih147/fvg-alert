import os
import hmac
import logging

from flask import Flask, request, abort

import requests as http_requests

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET")

MAX_FIELD_LENGTH = 256


def _verify_webhook_secret(req):
    """Reject requests that lack a valid X-Webhook-Secret header."""
    if not WEBHOOK_SECRET:
        logger.warning("WEBHOOK_SECRET is not set – webhook authentication is disabled")
        return
    token = req.headers.get("X-Webhook-Secret", "")
    if not hmac.compare_digest(token, WEBHOOK_SECRET):
        abort(403)


def _sanitize(value, field_name, max_length=MAX_FIELD_LENGTH):
    """Return a length-limited, stripped string or None on failure."""
    if value is None:
        return None
    value = str(value).strip()
    if len(value) > max_length:
        logger.warning("Field %s exceeded max length (%d), truncating", field_name, max_length)
        value = value[:max_length]
    return value


@app.route("/webhook", methods=["POST"])
def webhook():
    _verify_webhook_secret(request)

    if not TELEGRAM_TOKEN or not CHAT_ID:
        logger.error("TELEGRAM_TOKEN or CHAT_ID not configured")
        return "Server misconfigured", 500

    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        abort(400)

    symbol = _sanitize(data.get("ticker"), "ticker") or "Unknown"
    price = _sanitize(data.get("close"), "close") or "Unknown"
    message = _sanitize(data.get("message"), "message") or "FVG Alert!"

    text = (
        "\U0001f6a8 FVG Alert!\n"
        f"\U0001f4ca Symbol: {symbol}\n"
        f"\U0001f4b0 Price: {price}\n"
        f"\U0001f4e2 {message}"
    )

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        resp = http_requests.post(
            url,
            json={"chat_id": CHAT_ID, "text": text},
            timeout=10,
        )
        resp.raise_for_status()
    except http_requests.RequestException:
        logger.exception("Failed to send Telegram message")
        return "Upstream error", 502

    return "OK", 200


@app.route("/health", methods=["GET"])
def health():
    return "OK", 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
