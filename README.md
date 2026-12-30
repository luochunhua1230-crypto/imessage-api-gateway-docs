# iMessage, RCS & SMS Multi-Channel Messaging API Documentation
[← Visit Official Website (imessage.cc)](https://imessage.cc/)

Architecture notes, API specifications, and webhook delivery state machines for reliable outbound messaging across **iMessage**, **RCS**, and **SMS** fallback channels.

For live macOS VM cluster setups, complete API schemas, and technical support, visit our official documentation at **[iMessage Infrastructure Documentation](https://imessage.cc/)**.

## Core Capabilities

| Feature | Description |
| :--- | :--- |
| **Async Job Queues** | Non-blocking `POST /v1/tasks` endpoint returning `202 Accepted` |
| **Per-Node Pacing** | Independent hourly rate limiting to protect sender reputation |
| **Multi-Channel Fallback** | Automatic routing from iMessage to RCS/SMS when offline |
| **Delivery Receipts** | Auditable webhook states (`queued`, `sent`, `delivered`, `failed`, `read`) |

## Quick Start: Submit a Task

```bash
curl -X POST https://api.imessage.cc/v1/tasks \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "to": "+15550199",
    "channel": "auto",
    "content": "Hello from our messaging gateway.",
    "fallback": "sms"
  }'
  
## Webhook Listener Example
See [webhook_demo.py](./webhook_demo.py) for a complete Python Flask webhook listener example.
