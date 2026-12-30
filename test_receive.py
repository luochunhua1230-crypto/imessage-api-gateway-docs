import time
import unittest

import receive


class VerifyTests(unittest.TestCase):
    def setUp(self):
        receive.SEEN.clear()

    def test_valid_signature_passes(self):
        ts = str(int(time.time()))
        body = b'{"event_id":"e1","type":"delivered"}'
        ok, reason = receive.verify(ts, body, receive.sign(ts, body))
        self.assertTrue(ok, reason)

    def test_tampered_body_fails(self):
        ts = str(int(time.time()))
        body = b'{"event_id":"e1","type":"delivered"}'
        sig = receive.sign(ts, body)
        ok, reason = receive.verify(ts, body + b" ", sig)
        self.assertFalse(ok)
        self.assertEqual(reason, "signature mismatch")

    def test_expired_timestamp_fails(self):
        ts = str(int(time.time()) - receive.WINDOW_SECONDS - 30)
        body = b'{"event_id":"e1"}'
        ok, reason = receive.verify(ts, body, receive.sign(ts, body))
        self.assertFalse(ok)
        self.assertIn("replay window", reason)

    def test_duplicate_event_is_idempotent(self):
        event = {"event_id": "e2", "type": "delivered"}
        self.assertEqual(receive.handle_event(event), "delivered")
        self.assertEqual(receive.handle_event(event), "duplicate")

    def test_missing_event_id_raises(self):
        with self.assertRaises(ValueError):
            receive.handle_event({"type": "delivered"})


if __name__ == "__main__":
    unittest.main()
