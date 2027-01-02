# Racing Racers · Penpot to Rojo

## Milestone 3 · Send to Studio

Use Python 3.9+ and Rojo on PATH. No pip packages are required.

1. **Optional automatic uploads.** Copy `.env.example` to `.env` at the repo root. Set `ROBLOX_API_KEY` to a local [Open Cloud key](https://create.roblox.com/docs/cloud/guides/usage-assets) with Assets read/write access and `ROBLOX_CREATOR_ID` to your numeric Roblox user ID. Only user-owned uploads are supported. Keep the key private. Git ignores `.env`.
2. Double-click `start_pipeline.cmd` on Windows. Alternatively run `python serve_plugin.py`, `python converter/convert.py --watch` and `rojo serve` in three terminals from the repo root. Leave them running and connect the Studio Rojo plugin to the project. Stop each command with Ctrl+C.
3. Install or reopen **Penpot to Rojo** as described below. Select a board with a Windows-safe name and click **Send to Studio**. The local server saves `design/exports/<name>.json`, uploads uncached PNGs when configured, then builds `src/StarterGui/Generated/<name>.rbxmx`. A success confirms the local build. Studio sync depends on the Rojo connection.
4. For AI/MCP workflows drop JSON into `design/exports/` or PNGs into `design/assets/`. The watcher scans at startup and rebuilds on changes. With credentials, **all PNGs in that folder are eligible for upload**. Only put images there that you intend to publish. To retry after fixing credentials, restart the watcher.

The plugin sends JSON and base64 PNGs to loopback `POST /export` (64 MiB combined). Reopen the plugin after a server restart to refresh its session. Image fills use rendered layer PNGs named with the shape ID. Crops, effects, rotation and children can be baked into those renders, so use separate flat image layers for best results. The uploader stores filename-to-URI mappings and a `_sha256` hash-to-URI cache in `design/assets.json`. Existing manual layer mappings take precedence. Without credentials you can still build using cached or manual mappings. New unmapped images remain blank. Roblox moderation may delay display.

## Manual conversion

```sh
python converter/convert.py route_select.json
python -m unittest discover -s converter
rojo build default.project.json -o preview.rbxlx
```

The last command requires Rojo. Open preview.rbxlx in Studio and press Play to view the cards. For an existing Rojo setup, run `rojo serve` and connect from Studio. The generated model is also committed at `src/StarterGui/Generated/route_select.rbxmx` for direct import under StarterGui. Choose one import method to avoid duplicates.

Omit the filename to rebuild all boards. Each input produces a ScreenGui named after the board with a full-screen Frame. Use matching board and filename stems for consistent naming in Rojo. Keep event handlers in `src/StarterGui/Controllers/`. The sample buttons are visual only.

## Load the Penpot companion

1. If the launcher is not running, run `python serve_plugin.py` from the repo root.
2. In a Penpot design, open **Plugins → Plugin Manager** (Ctrl+Alt+P). Install from `http://127.0.0.1:4401/manifest.json`, grant content read and downloads, then launch **Penpot to Rojo**. Allow local network access if prompted.
3. For the offline fallback, select one board in Layers and click **Download JSON**. Save or move the file into `design/exports/`, then run `python converter/convert.py`. For a board named `route_select`, the output is `src/StarterGui/Generated/route_select.rbxmx`.

Download JSON omits PNG data. The plugin preserves visible layer names and child order, skips hidden layers and references images by name. Add image IDs to `design/assets.json` separately. Use uniform corners and simple layouts for the closest match. The converter supports one stroke, linear gradients and a single grid gap (column gap). Radial gradients become linear. Mixed text styles, per-stop opacity and reverse/wrapping layouts are not reproduced.

Run `python -m unittest discover -s tests` for HTTP and mocked upload tests. For a smoke test with simulated Penpot data, run `node tests/plugin.test.js` (Node 18+). It prints the downloaded JSON. Node is only needed for this test.

## Milestone 1 export format

See [the sample](design/exports/route_select.json). This is a nested JSON contract for a companion exporter, not a native Penpot project archive.

- Supply a board object directly or inside `{"board": ...}`. Each node has a name, positive width and height, optional parent-local x and y, rotation in degrees and ordered children. The board origin is reset to zero.
- Names are preserved. See [RULES.md](RULES.md) for tags and suffixes. Append _ratio after a control suffix to combine them. Text accepts text or characters, plus textColor. Use type text for labels.
- Use hex RGB fill, cornerRadius, stroke with color and thickness, and gradient with rotation and 2–20 ordered offset/color stops from 0 to 1. The first fill and stroke supply the base style. Penpot fills with fillColor, fillColorGradient or fillImage and strokes with strokeColor and strokeWidth are supported.
- For images, set image to a filename or use a fillImage object with a name. Map the exact layer name or filename in design/assets.json, e.g. `{"flag.png":"rbxassetid://12345"}`. Layer names win. Missing mappings warn and leave the image empty.
- For automatic placement use `"layout":{"type":"flex","direction":"column","gap":12,"padding":8}` or type grid with optional columns, cellWidth and cellHeight. Grid defaults to the first child's dimensions. Padding may also specify left, right, top and bottom individually.
