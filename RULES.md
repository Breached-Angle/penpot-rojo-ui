# RULES.md — Penpot-to-Roblox Naming & Conversion Spec

Every layer in Penpot MUST follow these naming conventions so the converter emits the exact right Roblox Instance type.

## 1. Instance Mapping Rules
| Penpot Layer Pattern | Roblox Instance Class | Default Properties Applied |
| :--- | :--- | :--- |
| Ends with `_btn` or contains `[Button]` | `TextButton` (or `ImageButton` if it has an image fill) | `AutoButtonColor = false`, `BorderSizePixel = 0` |
| Ends with `_input` or contains `[Input]` | `TextBox` | `ClearTextOnFocus = false`, `BorderSizePixel = 0` |
| Ends with `_scroll` or contains `[Scroll]` | `ScrollingFrame` | `AutomaticCanvasSize = Y`, `ScrollBarThickness = 6` |
| Ends with `_viewport` or contains `[Viewport]` | `ViewportFrame` | `BackgroundTransparency = 1` (mount point for 3D car/track models) |
| Any Penpot **Text** layer or `[Text]` | `TextLabel` | `BackgroundTransparency = 1`, `TextScaled = true` |
| Contains image fill (or ends with `_img`) | `ImageLabel` | `BackgroundTransparency = 1`, `Image` mapped via `design/assets.json` |
| Everything else (rectangles, groups, boards) | `Frame` | `BorderSizePixel = 0` |

## 2. Layout & Responsive Sizing

The root is always a centered Frame inside CoreUISafeInsets. It fits the board's aspect ratio. ImageLabel and ImageButton use Fit and lock their own layer ratios. Text scales with inherited textSizeConstraint limits (12–72 by default). See the [README](README.md) for overrides.

- **No hardcoded pixel sizes for containers:** Always convert Position and Size using `UDim2.fromScale(x / parentW, y / parentH)`.
- **Aspect Ratios:** Any layer ending with `_ratio` receives a `UIAspectRatioConstraint` matching `width / height`.
- **Lists & Grids:** Penpot flex/grid containers emit `UIListLayout` or `UIGridLayout` + `UIPadding` instead of static child positions.
- **Rotation:** Preserve layer rotation as Roblox `Rotation`.
- **Styling:**
  - Corner radius → `UICorner` (`CornerRadius = UDim.new(0, radius)`)
  - Stroke/border → `UIStroke` (`Color`, `Thickness`, `ApplyStrokeMode = Border`)
  - Gradients → `UIGradient` (`ColorSequence`, `Rotation`)

## 3. Scriptability & Safety Rules
- **NEVER put gameplay/animation code inside generated UI files.**
- Generated `.rbxmx` / layout files live in `src/StarterGui/Generated/` and are treated as read-only build artifacts.
- Interactive logic (`TweenService`, hover `UIScale`, click events, 3D model cloning into `ViewportFrame`) lives in separate `.client.luau` controller scripts inside `src/StarterGui/Controllers/` that bind by layer name or `CollectionService` tags.
- Re-exporting from Penpot MUST overwrite only the visual tree, preserving all controller scripts.