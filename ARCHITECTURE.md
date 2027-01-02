# Pipeline architecture

The Penpot plugin reads the selected board. Its HTML panel sends JSON and rendered PNGs to the loopback server or downloads JSON alone. The server serves static plugin files, checks browser session tokens and validates the board before saving.

Both the server and watcher call `pipeline.py`. A local SQLite lock serializes builds. The uploader stores filename mappings and a SHA-256 cache under `_sha256` in `design/assets.json`. The converter writes XML models into `src/StarterGui/Generated/`. Rojo maps that folder alongside handwritten scripts in `src/StarterGui/Controllers/`.

## JSON contract

Supply a board object directly or inside `{"board": ...}`. Each node has a name, positive width and height, optional parent-local x and y, rotation in degrees and ordered children. The converter centers the root board in the available safe area and ignores its canvas position.

- Names are preserved. See [RULES.md](RULES.md) for tags and suffixes. Append _ratio after a control suffix to combine them. Text accepts text or characters, plus textColor. Use type text for labels.
- Use hex RGB fill, cornerRadius, stroke with color and thickness, and gradient with rotation and 2–20 ordered offset/color stops from 0 to 1. The first fill and stroke supply the base style. Penpot fills with fillColor, fillColorGradient or fillImage and strokes with strokeColor and strokeWidth are supported.
- For images, set image to a filename or use a fillImage object with a name. Map the exact layer name or filename in design/assets.json, e.g. `{"flag.png":"rbxassetid://12345"}`. Layer names win. Missing mappings warn and leave the image empty.
- For automatic placement use `"layout":{"type":"flex","direction":"column","gap":12,"padding":8}` or type grid with optional columns, cellWidth and cellHeight. Grid defaults to the first child's dimensions. Padding may also specify left, right, top and bottom individually.
