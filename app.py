from flask import Flask, request

from config import HOST, PORT
from utils import send_telegram_message, parse_webhook_data, format_alert_message

app = Flask(__name__)


@app.route('/webhook', methods=['POST'])
def webhook():
    data = parse_webhook_data(request.json)
    if data:
        text = format_alert_message(data["symbol"], data["price"], data["message"])
        send_telegram_message(text)
    return "OK", 200


if __name__ == '__main__':
    app.run(host=HOST, port=PORT)
