import logging
import os

from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

TELEGRAM_SEND_TIMEOUT = 10


@app.route('/webhook', methods=['POST'])
def webhook():
    if not TELEGRAM_TOKEN or not CHAT_ID:
        logger.error("TELEGRAM_TOKEN or CHAT_ID environment variable is not set")
        return jsonify({"error": "Server misconfiguration"}), 500

    if not request.is_json:
        logger.warning("Received non-JSON request (Content-Type: %s)", request.content_type)
        return jsonify({"error": "Content-Type must be application/json"}), 415

    try:
        data = request.get_json(force=False)
    except Exception:
        logger.exception("Failed to parse JSON body")
        return jsonify({"error": "Invalid JSON body"}), 400

    if not data:
        logger.warning("Empty or null JSON payload received")
        return jsonify({"error": "Empty JSON payload"}), 400

    symbol = data.get('ticker', 'Unknown')
    price = data.get('close', 'Unknown')
    message = data.get('message', 'FVG Alert!')

    text = (
        f"\U0001f6a8 FVG Alert!\n"
        f"\U0001f4ca Symbol: {symbol}\n"
        f"\U0001f4b0 Price: {price}\n"
        f"\U0001f4e2 {message}"
    )

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    try:
        resp = requests.post(
            url,
            json={"chat_id": CHAT_ID, "text": text},
            timeout=TELEGRAM_SEND_TIMEOUT,
        )
    except requests.ConnectionError:
        logger.exception("Connection error while sending Telegram message")
        return jsonify({"error": "Failed to connect to Telegram API"}), 502
    except requests.Timeout:
        logger.error("Telegram API request timed out after %ss", TELEGRAM_SEND_TIMEOUT)
        return jsonify({"error": "Telegram API request timed out"}), 504
    except requests.RequestException:
        logger.exception("Unexpected error while sending Telegram message")
        return jsonify({"error": "Failed to send Telegram message"}), 502

    if not resp.ok:
        logger.error(
            "Telegram API returned HTTP %s: %s", resp.status_code, resp.text
        )
        return jsonify({"error": "Telegram API error", "status": resp.status_code}), 502

    logger.info("Alert sent for %s at %s", symbol, price)
    return jsonify({"status": "sent"}), 200


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
