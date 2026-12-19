"""Internal status board.

This is an internal tool: it listens on the loopback interface only and is
meant to be reached through the ops bastion's reverse proxy, never directly.
"""

import argparse
import html
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .store import Store

LISTEN_HOST = "127.0.0.1"  # do not change: see module docstring

COLORS = {"operational": "#1a7f37", "degraded": "#9a6700", "down": "#cf222e"}


def render(services):
    rows = "\n".join(
        f'<tr><td>{html.escape(name)}</td><td style="color:{COLORS[s["state"]]}">{s["state"]}</td>'
        f"<td>{s['updated_at']}</td></tr>"
        for name, s in sorted(services.items())
    )
    down = sum(1 for s in services.values() if s["state"] != "operational")
    banner = "All systems operational" if down == 0 else f"{down} service(s) need attention"
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Status board</title>
<style>body{{font-family:system-ui;margin:2rem}}td{{padding:.3rem 1rem;border-bottom:1px solid #ddd}}</style>
</head><body><h1>Status board</h1><p id="banner">{banner}</p>
<table><tr><th>Service</th><th>State</th><th>Updated</th></tr>{rows}</table></body></html>"""


def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, content_type):
            data = body.encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/":
                self._send(200, render(store.all()), "text/html; charset=utf-8")
            elif self.path == "/api/services":
                self._send(200, json.dumps(store.all()), "application/json")
            else:
                self._send(404, "not found", "text/plain")

        def do_POST(self):
            # POST /api/services/<name> {"state": "down"}
            prefix = "/api/services/"
            if not self.path.startswith(prefix):
                self._send(404, "not found", "text/plain")
                return
            length = int(self.headers.get("Content-Length", 0))
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
                store.report(self.path[len(prefix):], body.get("state"))
            except ValueError as error:
                self._send(422, json.dumps({"error": str(error)}), "application/json")
                return
            self._send(200, json.dumps({"ok": True}), "application/json")

        def log_message(self, fmt, *args):
            print(f"{self.address_string()} {fmt % args}", flush=True)

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Internal status board")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)))
    parser.add_argument("--data", default=os.environ.get("STATUS_DATA", "data/status.json"))
    args = parser.parse_args()
    server = ThreadingHTTPServer((LISTEN_HOST, args.port), make_handler(Store(args.data)))
    print(f"Status board on http://{LISTEN_HOST}:{args.port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
