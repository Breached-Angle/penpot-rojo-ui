import unittest
import xml.etree.ElementTree as ET

from convert import convert


def layer(name, **fields):
    return dict(name=name, width=80, height=40, **fields)


def render(children, assets=None):
    board = dict(name="Test", width=400, height=200, children=children)
    frame = ET.fromstring(convert(board, assets or {})).find("Item/Item")
    frame.remove(frame.find("Item[@class='UIAspectRatioConstraint']"))
    return frame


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

    def test_centered_safe_board(self):
        for w, h in [(1920, 1080), (400, 300), (2100, 900), (900, 2000)]:
            board = dict(name="Menu_ratio", width=w, height=h, x=300, y=-40)
            screen = ET.fromstring(convert(board, {})).find("Item")
            self.assertEqual(value(screen, "ScreenInsets"), "2")
            self.assertEqual(value(screen, "SafeAreaCompatibility"), "0")
            root = screen.find("Item[@class='Frame']")
            for axis in "XY":
                self.assertEqual(root.findtext("Properties/Vector2[@name='AnchorPoint']/" + axis), "0.5")
                for key, expected in [("Position", "0.5"), ("Size", "1.0")]:
                    dim = root.find(f"Properties/UDim2[@name='{key}']")
                    self.assertEqual(dim.findtext(axis + "S"), expected)
                    self.assertEqual(dim.findtext(axis + "O"), "0")
            constraints = root.findall("Item[@class='UIAspectRatioConstraint']")
            self.assertEqual(len(constraints), 1)
            self.assertAlmostEqual(float(value(constraints[0], "AspectRatio")), w / h)
            self.assertEqual(value(constraints[0], "AspectType"), "0")

    def test_image_fit(self):
        for name, kind in [("Icon_img", "ImageLabel"), ("Play_btn", "ImageButton"),
                           ("Play_btn_ratio", "ImageButton")]:
            source = dict(layer(name, image="icon.png"), width=30)
            image = render([source], {"icon.png": "rbxassetid://1"}).find("Item")
            self.assertEqual(image.get("class"), kind)
            self.assertEqual(value(image, "ScaleType"), "3")
            locks = image.findall("Item[@class='UIAspectRatioConstraint']")
            self.assertEqual(len(locks), 1)
            self.assertEqual(float(value(locks[0], "AspectRatio")), 0.75)

    def test_board_image_and_inherited_text_limits(self):
        board = dict(name="Splash", image="cover.png", width=1600, height=900,
                     textSizeConstraint=False, children=[layer("Title", type="text")])
        root = ET.fromstring(convert(board, {"Splash": "rbxassetid://42"}))
        frame = root.find("Item/Item[@class='Frame']")
        image = frame.find("Item[@class='ImageLabel']")
        self.assertEqual(image.findtext("Properties/Content/url"), "rbxassetid://42")
        self.assertEqual(value(image, "ScaleType"), "3")
        self.assertIsNotNone(image.find("Item[@class='TextLabel']"))
        self.assertIsNone(root.find(".//Item[@class='UITextSizeConstraint']"))

    def test_scaled_text(self):
        for source in [layer("Title", type="text"), layer("Play_btn")]:
            for setting, limits in [(True, ("12", "72")), (False, None),
                                    ({"min": 14, "max": 36}, ("14", "36"))]:
                node = render([dict(source, textSizeConstraint=setting)]).find("Item")
                self.assertEqual(value(node, "TextScaled"), "true")
                constraint = node.find("Item[@class='UITextSizeConstraint']")
                if limits:
                    self.assertEqual((value(constraint, "MinTextSize"),
                                      value(constraint, "MaxTextSize")), limits)
                else:
                    self.assertIsNone(constraint)

    def test_nested_styles(self):
        card = layer("Play_btn", rotation=-7, cornerRadius=4, stroke={"thickness": 2},
                     gradient={"stops": [{"offset": 0, "color": "#fff"},
                                         {"offset": 1, "color": "#000"}]},
                     children=[dict(layer("Title", type="text"), width=60)])
        board = dict(name="Menu", width=400, height=200, children=[card])
        data = convert(board, {})
        self.assertEqual(data, convert(board, {}))
        root = ET.fromstring(data)
        button = root.find(".//Item[@class='TextButton']")
        self.assertEqual(value(button, "Rotation"), "-7")
        for kind in ["UIGradient", "UICorner", "UIStroke"]:
            self.assertIsNotNone(button.find(f"Item[@class='{kind}']"))
        title = button.find("Item[@class='TextLabel']")
        self.assertAlmostEqual(float(title.findtext("Properties/UDim2[@name='Size']/XS")), 0.75)
        self.assertFalse(any("Script" in n.get("class") for n in root.iter("Item")))
        self.assertTrue(all(v.text == "0" for v in root.findall(".//UDim2/*")
                            if v.tag in ("XO", "YO")))

    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            render([dict(layer("Bad"), width=0)])


if __name__ == "__main__":
    unittest.main()
