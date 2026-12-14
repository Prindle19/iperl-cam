#!/usr/bin/env python3
"""Stand-in for the ESP32-CAM's web server, to try html/focus.html without the board.

    python3 tools/mock_device.py --image path/to/meter-photo.jpg [--port 8099]
    open http://localhost:8099/focus.html

Serves the repo's SD-card html pages and answers /capture_with_flashlight, /capture,
/lighton and /lightoff the way the firmware does (the capture endpoints return the image).
Only binds to localhost.
"""
import argparse
import mimetypes
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HTML = Path(__file__).resolve().parent.parent / "firmware" / "sdcard-overlay" / "html"


def make_handler(image: Path):
    data = image.read_bytes()
    ctype = mimetypes.guess_type(image.name)[0] or "image/jpeg"

    class H(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="text/plain"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path in ("/capture", "/capture_with_flashlight"):
                delay = int(parse_qs(u.query).get("delay", ["2500" if u.path.endswith("light") else "0"])[0])
                time.sleep(min(max(delay, 0), 5000) / 1000)
                return self._send(200, data, ctype)
            if u.path in ("/lighton", "/lightoff"):
                return self._send(200, f"Light switched {'on' if u.path == '/lighton' else 'off'}".encode())
            f = (HTML / u.path.lstrip("/")).resolve()
            if HTML in f.parents and f.is_file():
                return self._send(200, f.read_bytes(), mimetypes.guess_type(f.name)[0] or "application/octet-stream")
            return self._send(404, b"not found")

        def log_message(self, fmt, *args):
            pass

    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True, type=Path)
    ap.add_argument("--port", type=int, default=8099)
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(a.image))
    print(f"mock device on http://localhost:{a.port}/focus.html (Ctrl-C to stop)")
    srv.serve_forever()


if __name__ == "__main__":
    main()
