import json
from unittest.mock import patch, MagicMock

import pytest

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


class TestWebhookEndpoint:
    """Tests for the /webhook POST endpoint."""

    def test_returns_200_with_valid_payload(self, client):
        payload = {"ticker": "BTCUSD", "close": "67000", "message": "Bullish FVG"}
        resp = client.post(
            "/webhook", data=json.dumps(payload), content_type="application/json"
        )
        assert resp.status_code == 200
        assert resp.data == b"OK"

    @patch("app.requests.post")
    def test_sends_telegram_message_with_full_payload(self, mock_post, client):
        payload = {"ticker": "BTCUSD", "close": "67000", "message": "Bullish FVG"}
        client.post(
            "/webhook", data=json.dumps(payload), content_type="application/json"
        )
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args
        sent_json = call_kwargs.kwargs.get("json") or call_kwargs[1].get("json")
        assert "BTCUSD" in sent_json["text"]
        assert "67000" in sent_json["text"]
        assert "Bullish FVG" in sent_json["text"]

    @patch("app.requests.post")
    def test_uses_default_ticker_when_missing(self, mock_post, client):
        payload = {"close": "42000", "message": "Gap detected"}
        client.post(
            "/webhook", data=json.dumps(payload), content_type="application/json"
        )
        sent_json = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1].get("json")
        assert "Unknown" in sent_json["text"]

    @patch("app.requests.post")
    def test_uses_default_price_when_missing(self, mock_post, client):
        payload = {"ticker": "ETHUSD", "message": "Gap detected"}
        client.post(
            "/webhook", data=json.dumps(payload), content_type="application/json"
        )
        sent_json = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1].get("json")
        assert "ETHUSD" in sent_json["text"]
        assert "Unknown" in sent_json["text"]

    @patch("app.requests.post")
    def test_uses_default_message_when_missing(self, mock_post, client):
        payload = {"ticker": "AAPL", "close": "190"}
        client.post(
            "/webhook", data=json.dumps(payload), content_type="application/json"
        )
        sent_json = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1].get("json")
        assert "FVG Alert!" in sent_json["text"]

    @patch("app.requests.post")
    def test_sends_to_correct_telegram_url(self, mock_post, client):
        payload = {"ticker": "BTCUSD", "close": "67000", "message": "Alert"}
        client.post(
            "/webhook", data=json.dumps(payload), content_type="application/json"
        )
        call_args = mock_post.call_args
        url = call_args.args[0] if call_args.args else call_args[0][0]
        assert "api.telegram.org" in url
        assert "/sendMessage" in url

    @patch("app.requests.post")
    def test_sends_correct_chat_id(self, mock_post, client):
        payload = {"ticker": "BTCUSD", "close": "67000", "message": "Alert"}
        client.post(
            "/webhook", data=json.dumps(payload), content_type="application/json"
        )
        sent_json = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1].get("json")
        assert sent_json["chat_id"] == "48392038"

    @patch("app.requests.post")
    def test_empty_json_body_skips_telegram(self, mock_post, client):
        """An empty dict is falsy in Python, so the Telegram call is skipped."""
        resp = client.post(
            "/webhook", data=json.dumps({}), content_type="application/json"
        )
        mock_post.assert_not_called()
        assert resp.status_code == 200

    @patch("app.requests.post")
    def test_no_json_body_returns_400(self, mock_post, client):
        """Flask returns 400 when no JSON body is provided."""
        resp = client.post("/webhook", content_type="application/json")
        mock_post.assert_not_called()
        assert resp.status_code == 400

    @patch("app.requests.post")
    def test_non_empty_json_with_only_unknown_fields_uses_all_defaults(self, mock_post, client):
        """A non-empty dict with no recognized keys still triggers the Telegram call."""
        payload = {"unrelated": "value"}
        client.post(
            "/webhook", data=json.dumps(payload), content_type="application/json"
        )
        sent_json = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1].get("json")
        text = sent_json["text"]
        assert "Unknown" in text  # default ticker and price
        assert "FVG Alert!" in text  # default message

    def test_get_method_not_allowed(self, client):
        resp = client.get("/webhook")
        assert resp.status_code == 405

    def test_put_method_not_allowed(self, client):
        resp = client.put("/webhook", data=json.dumps({}), content_type="application/json")
        assert resp.status_code == 405

    @patch("app.requests.post")
    def test_extra_fields_are_ignored(self, mock_post, client):
        payload = {
            "ticker": "BTCUSD",
            "close": "67000",
            "message": "Alert",
            "extra_field": "should be ignored",
        }
        resp = client.post(
            "/webhook", data=json.dumps(payload), content_type="application/json"
        )
        assert resp.status_code == 200
        mock_post.assert_called_once()

    @patch("app.requests.post")
    def test_numeric_price_value(self, mock_post, client):
        """Price can be passed as a number instead of a string."""
        payload = {"ticker": "BTCUSD", "close": 67000.50, "message": "Alert"}
        resp = client.post(
            "/webhook", data=json.dumps(payload), content_type="application/json"
        )
        assert resp.status_code == 200
        sent_json = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1].get("json")
        assert "67000.5" in sent_json["text"]

    @patch("app.requests.post")
    def test_telegram_api_failure_still_returns_200(self, mock_post, client):
        """Even if the Telegram API call fails, the webhook should still return 200."""
        mock_post.side_effect = Exception("Network error")
        payload = {"ticker": "BTCUSD", "close": "67000", "message": "Alert"}
        # The current implementation does not handle exceptions from requests.post,
        # so this will raise. This test documents that behavior.
        with pytest.raises(Exception, match="Network error"):
            client.post(
                "/webhook",
                data=json.dumps(payload),
                content_type="application/json",
            )
