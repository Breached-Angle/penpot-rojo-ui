# Racing Racers · Penpot to Rojo

Run from the repository root with Python 3.9 or newer. No pip install or local HTTP bridge is required.

```sh
python converter/convert.py route_select.json
python -m unittest discover -s converter
rojo build default.project.json -o preview.rbxlx
```

The last command requires Rojo. Open preview.rbxlx in Studio and press Play to view the cards. For an existing Rojo setup, run `rojo serve` and connect from Studio. The generated model is also committed at `src/StarterGui/Generated/route_select.rbxmx` for direct import under StarterGui. Choose one import method to avoid duplicates.

Omit the filename to rebuild all boards. Each input produces a ScreenGui named after the board with a full-screen Frame. Use matching board and filename stems for consistent naming in Rojo. Keep event handlers in `src/StarterGui/Controllers/`. The sample buttons are visual only.

## Milestone 1 export format

See [the sample](design/exports/route_select.json). This is a nested JSON contract for a companion exporter, not a native Penpot project archive.

- Supply a board object directly or inside `{"board": ...}`. Each node has a name, positive width and height, optional parent-local x and y, rotation in degrees and ordered children. The board origin is reset to zero.
- Names are preserved. See [RULES.md](RULES.md) for tags and suffixes. Append _ratio after a control suffix to combine them. Text accepts text or characters, plus textColor. Use type text for labels.
- Use hex RGB fill, cornerRadius, stroke with color and thickness, and gradient with rotation and 2–20 ordered offset/color stops from 0 to 1. The first fill and stroke supply the base style. Penpot fills with fillColor, fillColorGradient or fillImage and strokes with strokeColor and strokeWidth are supported.
- For images, set image to a filename or use a fillImage object with a name. Map the exact layer name or filename in design/assets.json, e.g. `{"flag.png":"rbxassetid://12345"}`. Layer names win. Missing mappings warn and leave the image empty.
- For automatic placement use `"layout":{"type":"flex","direction":"column","gap":12,"padding":8}` or type grid with optional columns, cellWidth and cellHeight. Grid defaults to the first child's dimensions. Padding may also specify left, right, top and bottom individually.
