import hmac
import hashlib
from flask import Flask, request, jsonify

app = Flask(__name__)

# Replace with your actual webhook signing secret from https://imessage.cc/
WEBHOOK_SECRET = "your_webhook_secret_here"

def verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify HMAC-SHA256 signature sent by the messaging gateway."""
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

@app.route("/webhook/imessage", methods=["POST"])
def handle_webhook():
    signature = request.headers.get("X-Gateway-Signature", "")
    if not verify_signature(request.data, signature, WEBHOOK_SECRET):
        return jsonify({"error": "Invalid signature"}), 401

    event = request.get_json()
    task_id = event.get("task_id")
    status = event.get("status")  # queued | sent | delivered | failed | read
    recipient = event.get("to")
    channel = event.get("channel")  # imessage | rcs | sms

    print(f"[Webhook] Task {task_id} -> {recipient} ({channel}): {status}")

    # Add your own database update or notification logic here
    if status == "delivered":
        print(f"Message {task_id} successfully delivered via {channel}.")
    elif status == "failed":
        print(f"Message {task_id} failed. Fallback routing may be triggered.")

    return jsonify({"received": True}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
