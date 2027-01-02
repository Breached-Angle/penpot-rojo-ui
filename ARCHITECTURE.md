# ARCHITECTURE.md — `penpot-rojo-ui` Pipeline Blueprint

## 1. Repository Structure
```text
penpot-rojo-ui/
├── CONTEXT.md               # History & why HTTP/Penpot Bridge failed
├── RULES.md                 # Naming -> Roblox Instance mapping spec
├── ARCHITECTURE.md          # This file
├── README.md                # Quick-start guide
├── .gitignore               # Ignore .env, *.rbxl, node_modules, __pycache__
├── default.project.json     # Rojo project config ($ignoreUnknownInstances: true)
├── plugin/                  # Penpot Companion Plugin (UI + JSON exporter)
│   ├── manifest.json
│   └── plugin.js
├── converter/               # Local converter: Penpot JSON -> .rbxmx / .luau
│   └── convert.py
├── design/
│   ├── exports/             # Raw JSON exported from Penpot plugin / MCP
│   ├── assets/              # Exported PNG icons, stickers, badges
│   └── assets.json          # Maps layer/file name -> "rbxassetid://..."
└── src/
    └── StarterGui/
        ├── Generated/       # Converter outputs (.rbxmx or .luau) go here
        └── Controllers/     # Handwritten .client.luau logic (never overwritten)