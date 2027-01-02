import unittest
import xml.etree.ElementTree as ET

from convert import EXPORTS, convert, read


def layer(name, **fields):
    return dict(name=name, width=80, height=40, **fields)


def render(children, assets=None):
    board = dict(name="Test", width=400, height=200, children=children)
    return ET.fromstring(convert(board, assets or {})).find("Item/Item")


def value(node, name):
    return node.find(f"Properties/*[@name='{name}']").text


class ConversionTests(unittest.TestCase):
    def test_controls(self):
        for suffix, tag, kind, key, expected in [
            ("_btn", "Button", "TextButton", "AutoButtonColor", "false"),
            ("_input", "Input", "TextBox", "ClearTextOnFocus", "false"),
            ("_scroll", "Scroll", "ScrollingFrame", "AutomaticCanvasSize", "2"),
            ("_viewport", "Viewport", "ViewportFrame", "BackgroundTransparency", "1"),
            ("_img", None, "ImageLabel", "BackgroundTransparency", "1"),
        ]:
            for name in ("Go" + suffix, f"[{tag}] Go"):
                if tag is None and name.startswith("["):
                    continue
                control = render([layer(name)], {name: "rbxassetid://1"}).find("Item")
                self.assertEqual(control.get("class"), kind)
                self.assertEqual(value(control, key), expected)
                self.assertEqual(value(control, "BorderSizePixel"), "0")
                if kind == "ScrollingFrame":
                    self.assertEqual(value(control, "ScrollBarThickness"), "6")
        for node in render([layer("[Text] Name"), layer("Name", type="text")]).findall("Item"):
            self.assertEqual(node.get("class"), "TextLabel")
            self.assertEqual(value(node, "TextScaled"), "true")

    def test_image_and_ratio(self):
        source = layer("Play_btn_ratio", fills=[{"fillImage": {"name": "play.png"}}])
        for key in ("Play_btn_ratio", "play.png"):
            node = render([source], {key: "rbxassetid://42"}).find("Item")
            self.assertEqual(node.get("class"), "ImageButton")
            self.assertEqual(node.findtext("Properties/Content/url"), "rbxassetid://42")
            self.assertEqual(value(node.find("Item"), "AspectRatio"), "2.0")

    def test_layout(self):
        for mode, kind in [("flex", "UIListLayout"), ("grid", "UIGridLayout")]:
            node = render([layer("Panel", layout={"type": mode, "padding": 5},
                                 children=[layer("A"), layer("B")])]).find("Item")
            self.assertIsNotNone(node.find(f"Item[@class='{kind}']"))
            self.assertIsNotNone(node.find("Item[@class='UIPadding']"))
            for i, child in enumerate(node.findall("Item[@class='Frame']")):
                self.assertIsNone(child.find("Properties/*[@name='Position']"))
                self.assertEqual(value(child, "LayoutOrder"), str(i))

    def test_sample(self):
        board = read(EXPORTS / "route_select.json")
        data = convert(board, {})
        self.assertEqual(data, convert(board, {}))
        root = ET.fromstring(data)
        cards = root.findall(".//Item[@class='TextButton']")
        self.assertEqual([value(c, "Name") for c in cards],
                         ["Apex_btn", "Dirt_btn", "Underground_btn"])
        for card in cards:
            self.assertEqual(value(card, "Rotation"), "-7")
            for kind in ["UIGradient", "UICorner", "UIStroke"]:
                self.assertIsNotNone(card.find(f"Item[@class='{kind}']"))
            title = card.findall("Item[@class='TextLabel']")[1]
            self.assertAlmostEqual(float(title.findtext("Properties/UDim2[@name='Size']/XS")), 328 / 360)
        self.assertFalse(any("Script" in n.get("class") for n in root.iter("Item")))
        self.assertTrue(all(v.text == "0" for v in root.findall(".//UDim2/*")
                            if v.tag in ("XO", "YO")))

    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            render([dict(layer("Bad"), width=0)])


if __name__ == "__main__":
    unittest.main()
