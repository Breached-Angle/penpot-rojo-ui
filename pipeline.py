"""Shared build path for the HTTP handler and directory watcher."""
import base64
from contextlib import contextmanager
import re
import sqlite3
import time

from converter.convert import convert, read
from uploader.upload_assets import PNG, ROOT, save_json, sync, write


@contextmanager
def exclusive(root):
    # SQLite releases this cross-process lock even on abrupt Windows shutdown.
    db = sqlite3.connect(root / ".pipeline.lock", timeout=300)
    try:
        db.execute("BEGIN IMMEDIATE")
        yield
    finally:
        db.close()


def filename(name):
    if (not isinstance(name, str) or not name.strip(" .") or len(name) > 180
            or re.search(r'[<>:"/\\|?*\x00-\x1f]|[ .]$', name)
            or re.match(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", name, re.I)):
        raise ValueError("Use a valid Windows filename for the board and images")
    return name


def build(root, path, board, assets):
    target = root / "src/StarterGui/Generated" / path.with_suffix(".rbxmx").name
    data = convert(board, assets)
    if not target.exists() or target.read_bytes() != data:
        write(target, data)
    print("Built", target.name, flush=True)


def export(root, payload):
    board = payload.get("board", payload)
    name = filename(board["name"])
    path = root / "design/exports" / (name + ".json")
    images = {}
    for entry in payload.get("images", []):
        key = filename(entry["name"])
        data = base64.b64decode(entry["data"], validate=True)
        if not key.endswith(".png") or not data.startswith(PNG) or key in images:
            raise ValueError("Expected unique PNG files")
        images[key] = data
    # Validate the tree before writing files or making billable API calls.
    convert(board, {key: "rbxassetid://0" for key in images})
    with exclusive(root):
        folder = root / "design/assets"
        for key, data in images.items():
            write(folder / key, data)
        save_json(path, board)
        assets, missing = sync(root, folder.glob("*.png"))
        build(root, path, board, assets)
    return {"model": name + ".rbxmx", "skipped": missing}


def snapshot(root):
    result = {}
    for pattern in ("design/exports/*.json", "design/assets/*.png"):
        for path in root.glob(pattern):
            try:
                stat = path.stat()
                result[path] = (stat.st_mtime_ns, stat.st_size)
            except FileNotFoundError:
                pass
    return result


def rebuild(root, selected=None):
    with exclusive(root):
        assets, missing = sync(root, (root / "design/assets").glob("*.png"))
        if missing:
            print("Missing .env credentials. Skipped:", ", ".join(missing))
        paths = [selected] if selected else sorted(root.glob("design/exports/*.json"))
        for path in paths:
            try:
                source = read(path)
                build(root, path, source.get("board", source), assets)
            except Exception as error:
                print("Build failed:", path.name, error, flush=True)


def watch(root=ROOT, selected=None):
    for folder in ("design/exports", "design/assets"):
        (root / folder).mkdir(parents=True, exist_ok=True)
    print("Watching Penpot exports and PNGs. Ctrl+C to stop.", flush=True)
    previous = None
    while True:
        current = snapshot(root)
        if current != previous:
            time.sleep(0.35)
            if snapshot(root) != current:
                continue
            try:
                rebuild(root, selected)
            except Exception as error:
                print("Pipeline error:", error, flush=True)
            previous = current
        time.sleep(0.5)
