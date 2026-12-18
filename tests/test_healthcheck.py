"""tools/healthcheck.py: 0 на живому сервісі, не 0 на мертвому."""

import importlib.util
import pathlib
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

SCRIPT = pathlib.Path(__file__).parent.parent / "tools" / "healthcheck.py"
spec = importlib.util.spec_from_file_location("healthcheck", SCRIPT)
healthcheck = importlib.util.module_from_spec(spec)
spec.loader.exec_module(healthcheck)


def serve(status: int):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(status if self.path == "/health" else 404)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


@pytest.mark.parametrize(("status", "code"), [(200, 0), (503, 1)])
def test_exit_code_follows_health_status(status, code):
    server = serve(status)
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        assert healthcheck.main(["healthcheck.py", base]) == code
    finally:
        server.shutdown()


def test_nobody_on_port_gives_nonzero():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    assert healthcheck.main(["healthcheck.py", f"http://127.0.0.1:{port}"]) == 2
