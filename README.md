# iMessage / RCS Webhook Receiver — Reference Implementation

A dependency-free Python reference receiver for iMessage and RCS delivery webhooks.
Clone it, run it, and see a signed webhook handled end to end **on your own machine** — no account, no cloud endpoint, no external service required.

This repository is a *receiver* sample. It does not call any remote API, so it works offline and is safe to run in CI.

## What it demonstrates

- HMAC-SHA256 signature verification over the raw request body
- Timestamp window checking (rejects replays older than 5 minutes)
- Constant-time comparison (`hmac.compare_digest`)
- Idempotent handling by `event_id`
- Delivery-status handling: `queued` -> `sent` -> `delivered` / `failed`, plus `read` receipts
- Zero third-party dependencies (standard library only)

## Quick start

```bash
python3 receive.py            # listens on 127.0.0.1:8787
```

In a second terminal, send a signed delivery event:

```bash
SECRET="demo-secret"
BODY='{"event_id":"evt_1001","type":"delivered","message_id":"m_8842","to":"+14155550123","ts":"2026-12-30T07:00:00Z"}'
TS=$(date +%s)
SIG=$(printf '%s.%s' "$TS" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.*= /sha256=/')

curl -sS -X POST http://127.0.0.1:8787/webhook \
  -H "content-type: application/json" \
  -H "x-timestamp: $TS" \
  -H "x-signature: $SIG" \
  --data-binary "$BODY"
```

Expected response:

```json
{"ok": true, "accepted": "evt_1001", "status": "delivered"}
```

Replay the same body with an old timestamp, or tamper with one byte of the body, and the receiver returns `401` — that is the point of the demo.

## Signature scheme

```
signed_payload = timestamp + "." + raw_body
signature      = "sha256=" + hex(HMAC_SHA256(secret, signed_payload))
```

Headers: `x-timestamp` (unix seconds), `x-signature`.
The body must be verified **raw**, before JSON parsing. Never sign a re-serialized copy.

## Files

| File | Purpose |
| --- | --- |
| `receive.py` | The receiver: signature check, replay window, idempotency, status log |
| `test_receive.py` | Unit tests for signature, replay, tamper and idempotency |
| `LICENSE` | MIT |

## Run the test

```bash
python3 -m unittest -q
```

Covers: valid signature, bad signature, expired timestamp, duplicate `event_id`.

## Production notes

- Terminate TLS in front of the receiver; never expose the raw port.
- Store the secret in an environment variable or secret manager, not in code.
- Persist `event_id` values in your database, not in memory, once you run more than one instance.
- Respond `2xx` fast, then process asynchronously; providers retry on non-2xx.

---

Built by [imessage.cc](https://imessage.cc/en.html) — bulk iMessage sending from real macOS instances, with delivery receipts.
