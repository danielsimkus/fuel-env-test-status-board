import json
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from tempfile import TemporaryDirectory

from statusboard.server import LISTEN_HOST, make_handler
from statusboard.store import Store


class StatusBoardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.server = ThreadingHTTPServer((LISTEN_HOST, 0), make_handler(Store(f"{self.tmp.name}/s.json")))
        self.base = f"http://{LISTEN_HOST}:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def post(self, path, payload):
        req = urllib.request.Request(self.base + path, data=json.dumps(payload).encode(), method="POST")
        return urllib.request.urlopen(req)

    def test_home_shows_seeded_services(self):
        body = urllib.request.urlopen(self.base + "/").read().decode()
        self.assertIn("1 service(s) need attention", body)
        self.assertIn("billing", body)

    def test_reporting_a_state_updates_the_board(self):
        self.post("/api/services/billing", {"state": "operational"})
        body = urllib.request.urlopen(self.base + "/").read().decode()
        self.assertIn("All systems operational", body)

    def test_unknown_state_is_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.post("/api/services/api", {"state": "sideways"})
        self.assertEqual(ctx.exception.code, 422)


if __name__ == "__main__":
    unittest.main()
