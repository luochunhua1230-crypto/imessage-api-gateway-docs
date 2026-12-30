#!/usr/bin/env python3
"""Dependency-free iMessage/RCS webhook receiver (reference implementation).

Verifies HMAC-SHA256 signatures over the raw body, rejects replays outside a
5-minute window, deduplicates by event_id, and logs delivery status changes.

    python3 receive.py          # 127.0.0.1:8787
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SECRET = os.environ.get("WEBHOOK_SECRET", "demo-secret")
PATH = "/webhook"
WINDOW_SECONDS = 300
MAX_BODY = 256 * 1024

SEEN: dict[str, str] = {}
TRANSPORT_MARK = "^"
EXT_CHARS = "^ { } \\ [ ~ ] | €"


def sign(timestamp: str, body: bytes, secret: str = SECRET) -> str:
    """Compute the x-signature value: 'sha256=' + hex HMAC over '<ts>.<body>'."""
    payload = f"{timestamp}.".encode("utf-8") + body
    return "sha256=" + hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def verify(timestamp: str, body: bytes, signature: str, secret: str = SECRET,
           now: float | None = None) -> tuple[bool, str]:
    """Return (ok, reason). Constant-time compare, replay window enforced."""
    if not timestamp.isdigit():
        return False, "bad timestamp format"
    now = time.time() if now is None else now
    if abs(now - int(timestamp)) > WINDOW_SECONDS:
        return False, "timestamp outside replay window"
    expected = sign(timestamp, body, secret)
    if not hmac.compare_digest(expected, signature or ""):
        return False, "signature mismatch"
    return True, "ok"


def handle_event(event: dict) -> str:
    event_id = str(event.get("event_id") or "")
    if not event_id:
        raise ValueError("event_id is required")
    if event_id in SEEN:
        return "duplicate"
    status = str(event.get("type") or event.get("status") or "unknown").lower()
    SEEN[event_id] = status
    print(json.dumps({
        "event_id": event_id,
        "status": status,
        "to": event.get("to"),
        "message_id": event.get("message_id"),
        "received_at": datetime.now(timezone.utc).isoformat(),
    }), flush=True)
    return status


class Handler(BaseHTTPRequestHandler):
    server_version = "webhook-receiver/1.0"

    def _reply(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:  # noqa: N802
        if self.path.split("?")[0] != PATH:
            self._reply(404, {"ok": False, "error": "not found"})
            return
        length = int(self.headers.get("content-length") or 0)
        if length <= 0 or length > MAX_BODY:
            self._reply(413, {"ok": False, "error": "bad content-length"})
            return
        raw = self.rfile.read(length)
        ok, reason = verify(self.headers.get("x-timestamp", ""), raw,
                            self.headers.get("x-signature", ""))
        if not ok:
            self._reply(401, {"ok": False, "error": reason})
            return
        try:
            event = json.loads(raw.decode("utf-8"))
            if not isinstance(event, dict):
                raise ValueError("payload must be a JSON object")
            status = handle_event(event)
        except (ValueError, json.JSONDecodeError) as exc:
            self._reply(400, {"ok": False, "error": str(exc)})
            return
        self._reply(200, {"ok": True, "accepted": event["event_id"], "status": status})

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))


def main(host: str = "127.0.0.1", port: int = 8787) -> None:
    srv = ThreadingHTTPServer((host, port), Handler)
    print(f"listening on http://{host}:{port}{PATH}  (secret={SECRET!r})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopping", flush=True)
    finally:
        srv.server_close()


if __name__ == "__main__":
    main(port=int(os.environ.get("PORT", "8787")))
