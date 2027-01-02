"""Serve only the static Penpot companion on loopback for local development."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class PluginHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(Path(__file__).parent / "plugin"), **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 4401), PluginHandler) as server:
        print("Install from http://127.0.0.1:4401/manifest.json")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
