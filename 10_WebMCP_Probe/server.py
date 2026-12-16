"""Serve the synthetic WebMCP probe on IPv4 loopback."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

LOOPBACK = "127.0.0.1"
STATIC = Path(__file__).resolve().parent
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/probe.js": ("probe.js", "text/javascript; charset=utf-8"),
    "/probe.css": ("probe.css", "text/css; charset=utf-8"),
}
CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
)


class ProbeServer(HTTPServer):
    allow_reuse_address = False

    def __init__(self, port):
        self.assets = {
            route: (content_type, (STATIC / filename).read_bytes())
            for route, (filename, content_type) in ASSETS.items()
        }
        super().__init__((LOOPBACK, port), ProbeHandler)
        self.host = f"{LOOPBACK}:{self.server_port}"
        self.origin = f"http://{self.host}"

    def get_request(self):
        client, address = super().get_request()
        client.settimeout(3)
        return client, address


class ProbeHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_asset(self, status, content_type, body):
        self.send_response_only(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        request_origins = self.headers.get_all("Origin", [])
        fetch_site = self.headers.get("Sec-Fetch-Site")
        if (self.headers.get_all("Host") != [self.server.host]
                or request_origins not in ([], [self.server.origin])
                or fetch_site not in (None, "none", "same-origin")):
            self.send_asset(403, "text/plain", b"Origin or Host rejected")
            return
        asset = self.server.assets.get(self.path)
        if asset is None:
            self.send_asset(404, "text/plain", b"Not found")
            return
        self.send_asset(200, *asset)

    do_HEAD = do_GET


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="loopback port (0 chooses a free port)")
    args = parser.parse_args()
    with ProbeServer(args.port) as server:
        print(f"WEBMCP_PROBE_READY {server.origin}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
