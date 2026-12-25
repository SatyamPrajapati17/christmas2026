"""GET /api/video?name=Riya returns the finished video. Used by Vercel and by app.py."""
import json
import re
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import christmas  # noqa: E402

# The title font draws Latin letters only.
NAME_RULE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9 .'\-]{1,20}")
one_at_a_time = threading.Lock()


class handler(BaseHTTPRequestHandler):
    def send(self, code, data, kind, cache="no-store"):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(data)

    def fail(self, code, message):
        self.send(code, json.dumps({"message": message}).encode(), "application/json")

    def do_GET(self):
        name = parse_qs(urlparse(self.path).query).get("name", [""])[0].strip()
        if not NAME_RULE.fullmatch(name):
            return self.fail(400, "Use 1 to 20 English letters, numbers or spaces.")
        try:
            # Only the temporary folder is writable on hosting services.
            with one_at_a_time, tempfile.TemporaryDirectory() as folder:
                out = Path(folder) / "wish.mp4"
                christmas.render(name, out)
                data = out.read_bytes()
        except BaseException as error:
            print(f"Render failed: {error!r}", file=sys.stderr)
            return self.fail(500, "The video could not be made. Please try again.")
        self.send(200, data, "video/mp4", "public, max-age=0, s-maxage=86400")
