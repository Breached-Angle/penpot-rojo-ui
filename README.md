# Penpot to Rojo

Turn a Penpot board into a responsive Roblox menu. Select the board and click **Send to Studio**. Once Rojo is connected, the local pipeline handles saving, image uploads, conversion and sync. You can keep editing your design without moving files by hand.

```mermaid
flowchart TD
    A[Penpot plugin] -->|Send to Studio| B[serve_plugin.py]
    B --> C{New PNGs and a key?}
    C -->|Yes| D[Open Cloud uploader]
    C -->|No| E[converter/convert.py]
    D --> E
    E -->|.rbxmx| F[Rojo]
    F --> G[Roblox Studio]
```

## Features

- **One-click export** saves board JSON in `design/exports/` and builds a script-free `.rbxmx` in `src/StarterGui/Generated/`.
- **Image caching** reuses Roblox asset IDs for identical PNG bytes, even after a rename. The SHA-256 cache and filename mappings live in `design/assets.json`.
- **Watch mode** picks up JSON and PNG files from other tools. Drop a board into `design/exports/` or an image into `design/assets/`.
- **Responsive defaults** center the board in the safe area, preserve proportions and scale text within adjustable limits.
- **Download JSON** lets you save a board without sending images or running the build.

## Prerequisites

- Git and [Python 3.9 or newer](https://www.python.org/downloads/). The pipeline uses only the Python standard library.
- [Rojo 7](https://rojo.space/docs/v7/getting-started/installation/), [Roblox Studio](https://create.roblox.com/docs/studio/setup) and the Rojo Studio plugin.
- A [Penpot](https://penpot.app/) design file.
- A free [Roblox Open Cloud API key](https://create.roblox.com/docs/cloud/guides/usage-assets) for automatic uploads. You can try the pipeline without one.

## Quick start on Windows

### 1. Get the project

Open PowerShell and run these commands.

```powershell
git clone https://github.com/Breached-Angle/penpot-rojo-ui.git
cd penpot-rojo-ui
python --version
Copy-Item .env.example .env
```

### 2. Configure image uploads (optional)

For a first test with rectangles and text, leave the placeholders unchanged. To upload images, open `.env` in a text editor. Replace the first value with an Open Cloud key granting **Assets read and write** access. Replace the second with the numeric user ID from your Roblox profile URL. This uploader uses a user account, not a group.

```dotenv
ROBLOX_API_KEY=your_api_key
ROBLOX_CREATOR_ID=your_numeric_user_id
```

Keep the key in the local `.env` file. Never paste it into Penpot or commit it. **With credentials configured, every PNG in `design/assets/` is eligible for upload**, including files already there at startup. Only place images there that you intend to upload to Roblox.

### 3. Install Rojo

Download the Windows archive from [Rojo releases](https://github.com/rojo-rbx/rojo/releases). Extract it, add the folder containing `rojo.exe` to your user `PATH`, and open a fresh PowerShell window in the project directory. Close Studio before installing the plugin.

```powershell
rojo --version
rojo plugin install
```

### 4. Start the pipeline

Double-click `start_pipeline.cmd` or run `.\start_pipeline.cmd` in PowerShell. Keep the server, watcher and Rojo windows open. Stop each process with Ctrl+C when finished.

On macOS or Linux, or to run each service separately, open three terminals in the project root. Run one command per terminal. Use `python3` if needed.

```sh
python serve_plugin.py
python converter/convert.py --watch
rojo serve
```

### 5. Install the Penpot plugin

Open a design in Penpot. Open **Plugins → Plugin Manager** (Ctrl+Alt+P) and install from this URL.

[http://127.0.0.1:4401/manifest.json](http://127.0.0.1:4401/manifest.json)

Grant content read and download permissions. Allow local network access if prompted. Launch **Penpot to Rojo**.

### 6. Connect Studio and send your first board

1. Open a test place in Studio. In **Plugins → Rojo**, connect to the address printed by `rojo serve`. Review the sync changes.
2. In Penpot, create a 1920 × 1080 board named `MainMenu`. Inside it, add a smaller board named `Play_btn` with a colored fill and a text layer that says “Play”. Select the entire `MainMenu` board in Layers.
3. Click **Send to Studio**. Look for `MainMenu.rbxmx` in `src/StarterGui/Generated/` and a ScreenGui under **StarterGui → Generated**. Press Play to preview it.
4. Add button behavior separately in `src/StarterGui/Controllers/`. The next export replaces the generated model. Keep your scripts outside that folder.

## Design and layer names

Use a Windows-safe board name such as `MainMenu`. The board name becomes the output filename. Child names determine Roblox classes.

| Penpot layer | Roblox output |
| --- | --- |
| `Play_btn` or `[Button] Play` | TextButton, or ImageButton with an image fill |
| `Search_input` or `[Input] Search` | TextBox |
| `Items_scroll` or `[Scroll] Items` | ScrollingFrame with automatic vertical canvas sizing |
| `Preview_viewport` or `[Viewport] Preview` | ViewportFrame for a 3D preview |
| Text layer or `[Text] Title` | TextLabel |
| `Logo_img` or an image fill | ImageLabel |
| Ordinary rectangle, board or group | Frame |
| Append `_ratio`, as in `Play_btn_ratio` | Adds an aspect ratio constraint to that control |

Design at **1920 × 1080** for a 16:9 reference. Keep important buttons away from edges and leave room for longer labels. The root board fits inside Roblox's CoreUISafeInsets. Narrower or wider screens can show extra space above and below or on the sides. Images use Fit and preserve their own layer ratios. Use Studio's device emulator to check phone, tablet and ultrawide layouts.

Text scales between 12 and 72 by default. In exported JSON, add `"textSizeConstraint": {"min": 14, "max": 48}` to a board or layer to override inherited limits, or `"textSizeConstraint": false` to keep scaling without limits. Re-exporting from Penpot replaces manual JSON edits.

Image fills are rendered as layer PNGs. Use separate, flat image layers to avoid baking in children, effects or rotation twice. Use uniform corners and simple layouts. Radial gradients become linear, and mixed text styling and wrapping layouts have limited support.

See [layer rules](RULES.md) and the [JSON format](ARCHITECTURE.md) for more details.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Rojo is missing from PATH | Add the extracted directory containing `rojo.exe` to PATH. Restart the terminal and run `rojo --version`. |
| Image looks stretched or cropped | Rebuild with this converter. Check that ScaleType is Fit and the image layer has one UIAspectRatioConstraint. Inspect the source PNG for baked-in cropping. |
| Plugin fails to load or shows a CORS error | Open the manifest URL in the same browser. Confirm the local server is running on port 4401 and local network access is allowed. Reopen the plugin after restarting the server to refresh its session token. |
| Uploads skipped or rejected | Confirm the file is named `.env`, not `.env.txt`. Check the numeric user ID, key permissions and any IP restrictions. Restart the watcher. Without credentials, cached IDs and manual mappings still work. |
| Model built but missing in Studio | Check the Rojo connection and project folder. A successful build confirms local file generation. Studio must be connected to sync it. |
| Need a manual export | Use **Download JSON**, save to `design/exports/` and run `python converter/convert.py`. Supply image IDs separately in `design/assets.json`. |

## Tests

Run from the repository root. Upload tests use mocks. Node 18+ is only needed for the plugin simulation.

```sh
python -m unittest discover -s converter
python -m unittest discover -s tests
node tests/plugin.test.js
```

## License

[MIT](LICENSE)
