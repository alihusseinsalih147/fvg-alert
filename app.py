from flask import Flask, request
import requests

app = Flask(__name__)

TELEGRAM_TOKEN = "8703264872:AAH0Jj7G6dfvAdmNwCNg-_K-QO5CY8n2kDk"
CHAT_ID = "48392038"

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    if data:
        symbol = data.get('ticker', 'Unknown')
        price = data.get('close', 'Unknown')
        message = data.get('message', 'FVG Alert!')
        
        text = f"""
🚨 FVG Alert!
📊 Symbol: {symbol}
💰 Price: {price}
📢 {message}
        """
        
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={
            "chat_id": CHAT_ID,
            "text": text
        })
    return "OK", 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)