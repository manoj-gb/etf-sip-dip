"""Serve frontend/src and proxy /api to the local API. Dev only."""

from __future__ import annotations

import http.client
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "src"
API = ("127.0.0.1", 8000)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path.startswith("/api/"):
            self._proxy()
            return
        if self.path == "/" or self.path.startswith("/?"):
            self.path = "/pages/screener/index.html"
        elif self.path == "/etf" or self.path.startswith("/etf?"):
            self.path = "/pages/etf-detail/index.html" + (("?" + self.path.split("?", 1)[1]) if "?" in self.path else "")
        elif self.path == "/sip" or self.path.startswith("/sip?"):
            self.path = "/pages/sip-plan/index.html"
        elif self.path == "/journal" or self.path.startswith("/journal?"):
            self.path = "/pages/journal/index.html"
        elif self.path == "/ledger" or self.path.startswith("/ledger?"):
            self.path = "/pages/ledger/index.html"
        elif self.path == "/lab" or self.path.startswith("/lab?"):
            self.path = "/pages/model-lab/index.html"
        elif self.path == "/backtests" or self.path.startswith("/backtests?"):
            self.path = "/pages/backtests/index.html"
        elif self.path == "/goal" or self.path.startswith("/goal?"):
            self.path = "/pages/goal/index.html"
        super().do_GET()

    def do_POST(self):
        self._proxy()

    def do_PUT(self):
        self._proxy()

    def do_DELETE(self):
        self._proxy()

    def _proxy(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length else None
        connection = http.client.HTTPConnection(*API, timeout=30)
        headers = {key: value for key, value in self.headers.items() if key.lower() != "host"}
        connection.request(self.command, self.path, body=body, headers=headers)
        upstream = connection.getresponse()
        self.send_response(upstream.status)
        for key, value in upstream.getheaders():
            if key.lower() == "transfer-encoding":
                continue
            self.send_header(key, value)
        payload = upstream.read()
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 5173), Handler).serve_forever()
