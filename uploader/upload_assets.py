"""Standard-library Roblox Open Cloud image uploader."""
import hashlib
import json
from pathlib import Path
import re
import secrets
import tempfile
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
API = "https://apis.roblox.com/assets/v1/"
PNG = b"\x89PNG\r\n\x1a\n"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    Path(tmp.name).replace(path)


def save_json(path, obj):
    write(path, (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode())


def credentials(root):
    env = root / ".env"
    values = {}
    if env.is_file():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            values[name.strip()] = value.strip().strip("'\"")
    key = values.get("ROBLOX_API_KEY")
    creator = values.get("ROBLOX_CREATOR_ID")
    if key == "your_api_key" or creator == "your_numeric_user_id":
        return None, None
    return key, creator


def upload(name, data, key, creator):
    if not creator.isdecimal():
        raise ValueError("ROBLOX_CREATOR_ID must be a numeric user ID")
    boundary = secrets.token_hex(24)
    meta = {"assetType": "Image", "displayName": Path(name).stem[:50],
            "description": "Penpot UI image",
            "creationContext": {"creator": {"userId": creator}}}
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="request"\r\n'
            f'Content-Type: application/json\r\n\r\n{json.dumps(meta)}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="fileContent"; '
            'filename="image.png"\r\nContent-Type: image/png\r\n\r\n').encode()
    body += data + f"\r\n--{boundary}--\r\n".encode()

    def call(path, payload=None):
        request = Request(API + path, data=payload)
        request.add_unredirected_header("x-api-key", key)
        if payload:
            request.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
        with urlopen(request, timeout=30) as response:
            return json.load(response)

    operation = call("assets", body)
    path = operation.get("path", "")
    for _ in range(60):
        if "error" in operation:
            raise RuntimeError("Roblox rejected " + name)
        if operation.get("done"):
            asset = str(operation["response"]["assetId"])
            if not asset.isdecimal():
                raise RuntimeError("Invalid Roblox asset ID")
            return "rbxassetid://" + asset
        if not re.fullmatch(r"operations/[\w-]+", path):
            raise RuntimeError("Invalid Roblox operation path")
        time.sleep(2)
        operation = call(path)
    raise TimeoutError("Roblox upload still pending: " + path)


def sync(root, paths):
    manifest = root / "design/assets.json"
    assets = json.loads(manifest.read_text(encoding="utf-8-sig")) if manifest.exists() else {}
    key, creator = credentials(root)
    cache = assets.get("_sha256", {})
    missing = []
    for path in sorted(paths):
        if not path.is_file() or path.is_symlink():
            continue
        data = path.read_bytes()
        if not data.startswith(PNG):
            raise ValueError("Expected PNG: " + path.name)
        digest = hashlib.sha256(data).hexdigest()
        uri = cache.get(digest)
        cached = bool(uri)
        if not uri:
            if not (key and creator):
                missing.append(path.name)
                continue
            uri = upload(path.name, data, key, creator)
            cache[digest] = uri
        if cached and assets.get(path.name) == uri:
            continue
        assets[path.name] = uri
        assets["_sha256"] = cache
        # Checkpoint each successful upload even if a later one fails.
        save_json(manifest, assets)
    return assets, missing


if __name__ == "__main__":
    _, missing = sync(ROOT, (ROOT / "design/assets").glob("*.png"))
    if missing:
        print("No credentials. Skipped:", ", ".join(missing))
