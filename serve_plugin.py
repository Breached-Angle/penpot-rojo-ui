"""Local Penpot companion. Never expose the project root or API key."""
import json
import secrets
import xml.etree.ElementTree as ET
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError

from pipeline import ROOT, export

TOKEN = secrets.token_urlsafe(32)
ORIGINS = {"http://127.0.0.1:4401", "http://localhost:4401", "https://design.penpot.app", "null"}


class PluginHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "plugin"), **kwargs)

    def end_headers(self):
        origin = self.headers.get("Origin")
        if self.path == "/export":
            if origin in ORIGINS:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Pipeline-Token")
                self.send_header("Access-Control-Allow-Private-Network", "true")
        elif self.path.split("?")[0] in ("/manifest.json", "/plugin.js", "/icon.svg"):
            self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def reply(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.split("?")[0] not in ("/", "/index.html"):
            return super().do_GET()
        html = (ROOT / "plugin/index.html").read_bytes().replace(b"__PIPELINE_TOKEN__", TOKEN.encode())
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def do_OPTIONS(self):
        self.send_response(204 if self.path == "/export" else 404)
        self.end_headers()

    def do_POST(self):
        if self.path != "/export":
            return self.reply(404, {"error": "Unknown endpoint"})
        origin = self.headers.get("Origin")
        if origin and (origin not in ORIGINS or self.headers.get("X-Pipeline-Token") != TOKEN):
            return self.reply(403, {"error": "Reopen the plugin to refresh the local session."})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Expected application/json"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 64 * 1024 * 1024:
                return self.reply(413, {"error": "Send 1 byte to 64 MiB of JSON"})
            payload = json.loads(self.rfile.read(size).decode("utf-8"))
            result = export(ROOT, payload)
        except (ValueError, TypeError, KeyError, AttributeError, ET.ParseError, RecursionError) as exc:
            return self.reply(400, {"error": str(exc)[:200]})
        except HTTPError as exc:
            return self.reply(502, {"error": f"Roblox upload failed (HTTP {exc.code})"})
        except Exception as exc:
            print("Pipeline failed:", exc)
            return self.reply(500, {"error": "Build failed. Check the server console."})
        self.reply(200, result)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 4401), PluginHandler) as server:
        print("Install from http://127.0.0.1:4401/manifest.json")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
