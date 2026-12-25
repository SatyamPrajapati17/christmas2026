"""Run the website on your own computer (or a Docker host): python app.py"""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from api.video import handler as VideoHandler

HERE = Path(__file__).resolve().parent
# Hosting services set PORT; on your own computer it is 3005 and private to you.
PORT = int(os.environ.get("PORT", 3005))
HOST = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"


class Handler(SimpleHTTPRequestHandler):
    send = VideoHandler.send
    fail = VideoHandler.fail

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/video":
            VideoHandler.do_GET(self)
        elif path in ("/", "/index.html") or path.startswith(("/assets/", "/fonts/")):
            super().do_GET()
        else:
            self.send_error(404)

    def list_directory(self, path):
        self.send_error(404)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Open http://localhost:{PORT}  (press Ctrl+C to stop)")
    ThreadingHTTPServer((HOST, PORT), partial(Handler, directory=str(HERE))).serve_forever()
