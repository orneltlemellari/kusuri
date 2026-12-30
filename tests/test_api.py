import http.client
import json
import threading
import unittest
from unittest.mock import patch
from app import Handler, ThreadingHTTPServer, EXAMPLE


class API(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def call(self, path, payload, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=4)
        try:
            c.request(
                "POST",
                path,
                json.dumps(payload),
                {"Content-Type": "application/json", **headers},
            )
            res = c.getresponse()
            return res.status, json.loads(res.read())
        finally:
            c.close()

    def test_origin(self):
        self.assertEqual(
            self.call("/load", {"csv": EXAMPLE}, Origin="https://example.org")[0], 403
        )

    def test_empty(self):
        self.assertEqual(self.call("/load", {})[0], 400)

    def test_model_offline(self):
        with patch("agent.ready", return_value=False):
            status, result = self.call(
                "/investigate",
                {"csv": EXAMPLE, "batch": "KS-1042", "question": "fees?"},
            )
            self.assertEqual(status, 503)
            self.assertNotIn("trace", result)

    def test_preview_without_ai(self):
        self.assertEqual(
            self.call(
                "/preview", {"csv": EXAMPLE, "batch": "KS-1042", "excluded": ["H-912"]}
            )[1]["paths"],
            [["F-217", "R-448"]],
        )
