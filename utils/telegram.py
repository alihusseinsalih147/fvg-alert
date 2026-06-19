import requests

from config import TELEGRAM_TOKEN, CHAT_ID


def send_telegram_message(text: str, chat_id: str = CHAT_ID, token: str = TELEGRAM_TOKEN) -> bool:
    """Send a message via the Telegram Bot API.

    Returns True if the message was sent successfully, False otherwise.
    """
    if not token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    response = requests.post(url, json={"chat_id": chat_id, "text": text})
    return response.ok
