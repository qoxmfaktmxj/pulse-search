from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Callable


class HealthRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        if self.path != "/health":
            self.send_response(404)
            self.end_headers()
            return

        payload = self.server.state_provider()  # type: ignore[attr-defined]
        body = json.dumps(payload).encode("utf-8")
        self.send_response(payload.get("http_status", 200))
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return


def start_health_server(
    host: str,
    port: int,
    state_provider: Callable[[], dict[str, object]],
) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), HealthRequestHandler)
    server.state_provider = state_provider  # type: ignore[attr-defined]
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server
