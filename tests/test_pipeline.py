import base64
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pipeline
import serve_plugin
from uploader import upload_assets as uploader


class PipelineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        override = patch.object(serve_plugin, "ROOT", self.root)
        override.start()
        self.addCleanup(override.stop)
        server = serve_plugin.ThreadingHTTPServer(("127.0.0.1", 0), serve_plugin.PluginHandler)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        self.url = f"http://127.0.0.1:{server.server_port}/export"
        self.board = {"name": "Route", "width": 400, "height": 200, "children": [
            {"name": "Car_img", "image": "car.png", "width": 100, "height": 50}]}
        self.model = self.root / "src/StarterGui/Generated/Route.rbxmx"
        (self.root / ".env").write_text("ROBLOX_API_KEY=fake\nROBLOX_CREATOR_ID=42\n")

    def post(self, value, token=serve_plugin.TOKEN):
        request = Request(self.url, json.dumps(value).encode(), headers={
            "Content-Type": "application/json", "Origin": "https://design.penpot.app",
            "X-Pipeline-Token": token})
        with urlopen(request, timeout=5) as response:
            return json.load(response)

    @patch("uploader.upload_assets.upload")
    def test_post_cache_and_change(self, upload):
        upload.side_effect = ["rbxassetid://11", "rbxassetid://22"]
        encoded = base64.b64encode(uploader.PNG + b"a").decode()
        value = {"board": self.board, "images": [{"name": "car.png", "data": encoded}]}
        self.assertEqual(self.post(value)["model"], "Route.rbxmx")
        self.assertEqual(json.loads((self.root / "design/exports/Route.json").read_text()), self.board)
        self.assertIn("rbxassetid://11", self.model.read_text())
        self.post(value)
        folder = self.root / "design/assets"
        (folder / "copy.png").write_bytes(uploader.PNG + b"a")
        pipeline.rebuild(self.root)
        self.assertEqual(upload.call_count, 1)
        (folder / "car.png").write_bytes(uploader.PNG + b"b")
        pipeline.rebuild(self.root)
        self.assertIn("rbxassetid://22", self.model.read_text())
        self.assertEqual(upload.call_count, 2)
        cache = json.loads((self.root / "design/assets.json").read_text())
        self.assertEqual(len(cache["_sha256"]), 2)
        self.assertEqual(cache["copy.png"], "rbxassetid://11")

    def test_placeholder_credentials_disable_uploads(self):
        (self.root / ".env").write_text("ROBLOX_API_KEY=your_api_key\nROBLOX_CREATOR_ID=your_numeric_user_id\n")
        self.assertEqual(uploader.credentials(self.root), (None, None))

    def test_cors_and_bad_requests(self):
        origin = "https://design.penpot.app"
        with urlopen(Request(self.url, method="OPTIONS", headers={"Origin": origin})) as r:
            self.assertEqual(r.headers["Access-Control-Allow-Origin"], origin)
            self.assertIn("POST", r.headers["Access-Control-Allow-Methods"])
        with self.assertRaises(HTTPError) as error:
            self.post(self.board, "wrong")
        self.assertEqual(error.exception.code, 403)
        for invalid in ["../outside", "CON", "bad:name"]:
            with self.assertRaises(HTTPError) as error:
                self.post(dict(self.board, name=invalid))
            self.assertEqual(error.exception.code, 400)
        self.assertFalse((self.root / "design").exists())

    @patch("uploader.upload_assets.upload")
    def test_offline(self, upload):
        (self.root / ".env").unlink()
        folder = self.root / "design/assets"
        folder.mkdir(parents=True)
        (folder / "car.png").write_bytes(uploader.PNG)
        self.assertEqual(self.post(self.board)["skipped"], ["car.png"])
        self.assertTrue(self.model.exists())
        upload.assert_not_called()

    @patch("uploader.upload_assets.time.sleep")
    @patch("uploader.upload_assets.urlopen")
    def test_operation_poll(self, request, sleep):
        request.side_effect = [io.BytesIO(body) for body in (
            b'{"path":"operations/abc"}', b'{"done":false}',
            b'{"done":true,"response":{"assetId":"123"}}')]
        self.assertEqual(uploader.upload("car.png", uploader.PNG, "test", "42"), "rbxassetid://123")
        create = request.call_args_list[0].args[0]
        self.assertIn(b'"assetType": "Image"', create.data)
        self.assertIn(b'name="fileContent"', create.data)
        self.assertTrue(request.call_args.args[0].full_url.endswith("/operations/abc"))
