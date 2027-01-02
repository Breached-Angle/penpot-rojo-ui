"""Convert nested Penpot board exports into script-free Roblox XML (Python 3.9+)."""
import argparse
import json
import math
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / "design/exports"
OUTPUT = ROOT / "src/StarterGui/Generated"


def prop(props, kind, name, value):
    element = ET.SubElement(props, kind, name=name)
    if isinstance(value, dict):
        for key, part in value.items():
            ET.SubElement(element, key).text = str(part)
    else:
        element.text = str(value).lower() if isinstance(value, bool) else str(value)


def item(parent, kind, name=None):
    node = ET.SubElement(parent, "Item", {"class": kind})
    props = ET.SubElement(node, "Properties")
    prop(props, "string", "Name", name or kind)
    return node, props


def scale(x, y):
    return {"XS": x, "XO": 0, "YS": y, "YO": 0}


def rgb(color):
    h = color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ValueError(f"Expected hex RGB, got {color!r}")
    return dict(zip("RGB", (v / 255 for v in bytes.fromhex(h))))


def dimensions(layer):
    w, h = float(layer["width"]), float(layer["height"])
    if not all(math.isfinite(n) and n > 0 for n in (w, h)):
        raise ValueError(f"{layer['name']} needs positive finite dimensions")
    return w, h


def classify(layer, image):
    name = layer["name"].lower().removesuffix("_ratio")
    for suffix, tag, kind in [
        ("_btn", "[button]", "ImageButton" if image else "TextButton"),
        ("_input", "[input]", "TextBox"),
        ("_scroll", "[scroll]", "ScrollingFrame"),
        ("_viewport", "[viewport]", "ViewportFrame"),
    ]:
        if name.endswith(suffix) or tag in name:
            return kind
    if "[text]" in name or layer.get("type", "").lower() == "text":
        return "TextLabel"
    return "ImageLabel" if image or name.endswith("_img") else "Frame"


def gradient(node, g, w, h):
    stops = sorted(g["stops"], key=lambda s: s["offset"])
    times = [s["offset"] for s in stops]
    if not (2 <= len(times) <= 20 and times[0] == 0 and times[-1] == 1
            and times == sorted(set(times))):
        raise ValueError("Use 2-20 distinct gradient stops spanning 0 to 1")
    _, p = item(node, "UIGradient")
    sequence = []
    for stop in stops:
        sequence.extend([stop["offset"], *rgb(stop["color"]).values(), 0])
    prop(p, "ColorSequence", "Color", " ".join(map(str, sequence)) + " ")
    angle = g.get("rotation", g.get("angle"))
    if angle is None:
        dx = g.get("endX", 1) - g.get("startX", 0)
        dy = g.get("endY", 0) - g.get("startY", 0)
        angle = math.degrees(math.atan2(dy * h, dx * w))
    prop(p, "float", "Rotation", angle)


def decorate(node, layer, fill, w, h):
    radius = layer.get("cornerRadius", layer.get("radius", layer.get("r1", 0)))
    if radius:
        _, p = item(node, "UICorner")
        prop(p, "UDim", "CornerRadius", {"S": 0, "O": round(radius)})
    stroke = (layer.get("stroke") or layer.get("border") or
              next(iter(layer.get("strokes", [])), None))
    if stroke:
        _, p = item(node, "UIStroke")
        prop(p, "Color3", "Color", rgb(stroke.get("strokeColor", stroke.get("color", "#000"))))
        thickness = stroke.get("strokeWidth", stroke.get("thickness", stroke.get("width", 1)))
        prop(p, "float", "Thickness", thickness)
        prop(p, "token", "ApplyStrokeMode", 1)  # Border
    g = layer.get("gradient") or fill.get("fillColorGradient") or fill.get("gradient")
    if g:
        gradient(node, g, w, h)


def layout(node, layer, w, h):
    spec = layer.get("layout") or {}
    if isinstance(spec, str):
        spec = {"type": spec}
    mode = spec.get("type", "").lower()
    if mode not in ("flex", "grid"):
        return False
    _, padding = item(node, "UIPadding")
    pad = spec.get("padding", layer.get("padding", 0))
    for side in ("Left", "Right", "Top", "Bottom"):
        value = pad.get(side.lower(), 0) if isinstance(pad, dict) else pad
        prop(padding, "UDim", "Padding" + side, {"S": 0, "O": round(value)})
    _, p = item(node, "UIGridLayout" if mode == "grid" else "UIListLayout")
    prop(p, "token", "SortOrder", 2)  # LayoutOrder
    gap = spec.get("gap", layer.get("gap", 0))
    if mode == "flex":
        vertical = spec.get("direction", layer.get("direction", "row")).lower() == "column"
        prop(p, "token", "FillDirection", int(vertical))
        prop(p, "UDim", "Padding", {"S": 0, "O": round(gap)})
    else:
        first = next(iter(layer.get("children", [])), {})
        cw = spec.get("cellWidth", first.get("width", w))
        ch = spec.get("cellHeight", first.get("height", h))
        prop(p, "UDim2", "CellSize", scale(cw / w, ch / h))
        prop(p, "UDim2", "CellPadding", scale(gap / w, gap / h))
        if "columns" in spec:
            prop(p, "int", "FillDirectionMaxCells", spec["columns"])
    return True


def emit(parent, layer, pw, ph, assets, order=None, *, root_board=False, text_limits=True):
    name = layer["name"]
    w, h = dimensions(layer)
    fills = layer.get("fills") or [layer.get("fill", {})]
    fills = [{"color": f} if isinstance(f, str) else f for f in fills]
    fill = fills[0]
    image = layer.get("image") or layer.get("imageFill")
    for f in fills:
        image = image or f.get("fillImage") or f.get("image")
        if f.get("type", "").lower() == "image":
            image = image or f
    kind = "Frame" if root_board else classify(layer, image)
    text_limits = layer.get("textSizeConstraint", text_limits)
    node, p = item(parent, kind, name)
    prop(p, "UDim2", "Size", scale(w / pw, h / ph))
    if root_board:
        prop(p, "Vector2", "AnchorPoint", {"X": 0.5, "Y": 0.5})
        prop(p, "UDim2", "Position", scale(0.5, 0.5))
    elif order is None:
        prop(p, "UDim2", "Position", scale(layer.get("x", 0) / pw, layer.get("y", 0) / ph))
    else:
        prop(p, "int", "LayoutOrder", order)
    prop(p, "float", "Rotation", layer.get("rotation", 0))
    prop(p, "int", "BorderSizePixel", 0)
    color = fill.get("fillColor", fill.get("color", layer.get("fillColor")))
    has_gradient = layer.get("gradient") or fill.get("fillColorGradient") or fill.get("gradient")
    transparent = kind in ("TextLabel", "ImageLabel", "ImageButton", "ViewportFrame")
    opacity = fill.get("fillOpacity", layer.get("opacity", 1))
    prop(p, "float", "BackgroundTransparency",
         1 if transparent or not (color or has_gradient) else 1 - opacity)
    prop(p, "Color3", "BackgroundColor3", rgb(color or "#fff"))
    if kind.endswith("Button"):
        prop(p, "bool", "AutoButtonColor", False)
    if kind == "TextBox":
        prop(p, "bool", "ClearTextOnFocus", False)
        prop(p, "string", "PlaceholderText", layer.get("placeholder", ""))
    if kind.startswith("Text"):
        prop(p, "string", "Text", layer.get("text", layer.get("characters", "")))
        prop(p, "bool", "TextScaled", True)
        prop(p, "token", "Font", 4)  # SourceSansBold
        ink = layer.get("textColor") or (color if kind == "TextLabel" else None)
        prop(p, "Color3", "TextColor3", rgb(ink or "#fff"))
        if text_limits is not False:
            limits = {} if text_limits is True else text_limits
            if not isinstance(limits, dict):
                raise ValueError(f"{name}: textSizeConstraint must be boolean or an object")
            low, high = limits.get("min", 12), limits.get("max", 72)
            if type(low) is not int or type(high) is not int or not 1 <= low <= high:
                raise ValueError(f"{name}: expected positive integer text limits, min <= max")
            _, sizes = item(node, "UITextSizeConstraint")
            prop(sizes, "int", "MinTextSize", low)
            prop(sizes, "int", "MaxTextSize", high)
    if kind.startswith("Image"):
        prop(p, "token", "ScaleType", 3)  # Fit
        if isinstance(image, dict):
            image = image.get("name") or image.get("file") or image.get("src")
        uri = assets.get(name) or assets.get(image)
        if not isinstance(uri, str):
            uri = None
        if not uri:
            print(f"Warning: missing asset for {name} ({image})", file=sys.stderr)
        prop(p, "Content", "Image", {"url": uri} if uri else {"null": ""})
    if kind == "ScrollingFrame":
        prop(p, "token", "AutomaticCanvasSize", 2)  # Y
        prop(p, "UDim2", "CanvasSize", scale(0, 0))
        prop(p, "int", "ScrollBarThickness", 6)
    if root_board or kind.startswith("Image") or name.lower().endswith("_ratio"):
        _, constraint = item(node, "UIAspectRatioConstraint")
        prop(constraint, "float", "AspectRatio", w / h)
        prop(constraint, "token", "AspectType", 0)  # FitWithinMaxSize
    decorate(node, layer, fill, w, h)
    if root_board and image:
        # Keep the board a Frame. Put its layout and children inside the fitted image.
        background = dict(name="Background_img", width=w, height=h, image=image,
                          children=layer.get("children", []))
        for key in ("layout", "gap", "padding", "direction"):
            if key in layer:
                background[key] = layer[key]
        background_assets = dict(assets, Background_img=assets.get(name))
        emit(node, background, w, h, background_assets, text_limits=text_limits)
        return
    managed = layout(node, layer, w, h)
    for i, child in enumerate(layer.get("children", [])):
        emit(node, child, w, h, assets, i if managed else None, text_limits=text_limits)


def convert(board, assets):
    root = ET.Element("roblox", version="4")
    screen, props = item(root, "ScreenGui", board["name"])
    prop(props, "token", "ZIndexBehavior", 1)  # Sibling
    prop(props, "token", "ScreenInsets", 2)  # CoreUISafeInsets
    prop(props, "token", "SafeAreaCompatibility", 0)  # None
    emit(screen, board, *dimensions(board), assets, root_board=True)
    for i, node in enumerate(root.iter("Item")):
        node.set("referent", f"RBX{i}")
    ET.indent(root)
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    ET.fromstring(data)
    return data


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", nargs="?", help="Export filename (default: all boards)")
    parser.add_argument("--watch", action="store_true", help="Watch JSON and PNG changes")
    args = parser.parse_args()
    paths = sorted(EXPORTS.glob("*.json"))
    if args.board:
        path = Path(args.board)
        if path.parent == Path("."):
            path = EXPORTS / path
        if path.resolve().parent != EXPORTS.resolve() or path.suffix != ".json":
            parser.error("Expected a JSON file in design/exports/")
        paths = [path]
    if args.watch:
        sys.path.insert(0, str(ROOT))
        from pipeline import watch
        try:
            watch(ROOT, paths[0] if args.board else None)
        except KeyboardInterrupt:
            pass
        return
    if not paths:
        parser.error("No JSON boards in design/exports/")
    try:
        manifest = ROOT / "design/assets.json"
        assets = read(manifest) if manifest.exists() else {}
        OUTPUT.mkdir(parents=True, exist_ok=True)
        for path in paths:
            source = read(path)
            data = convert(source.get("board", source), assets)
            target = OUTPUT / path.with_suffix(".rbxmx").name
            with tempfile.NamedTemporaryFile(dir=OUTPUT, delete=False) as tmp:
                tmp.write(data)
            Path(tmp.name).replace(target)
            print(target.relative_to(ROOT))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
