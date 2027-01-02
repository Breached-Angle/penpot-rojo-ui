# CONTEXT.md — Project History & Technical Constraints

## 1. Origin & Why We Switched to Penpot
- **Project:** *Racing_Racers* (Roblox Studio), featuring a 3-tier racing progression system (*Apex*, *Dirt*, *Underground*) with slanted route selection cards and responsive UI.
- **Why we left Figma:** Figma's free tier enforces strict monthly MCP read limits (20 calls/month), and the Education tier requires active-term SheerID verification. All Figma plugins and MCP rules were removed from the project.
- **Why Penpot:** Free, open-source, no subscription or monthly API read caps, and exports clean vector/layout data that AI agents can freely read and write via Penpot MCP.

## 2. What Happened with Penpot Bridge 4.0 (The Root Blocker)
We initially installed **Penpot Bridge 4.0** (3 pieces: Windows local helper running on `127.0.0.1:43129`, Penpot web companion plugin at `http://127.0.0.1:43129/manifest.json`, and the Studio `.rbxmx` plugin placed in `%LOCALAPPDATA%\Roblox\Plugins`).
- Penpot's web companion connected to the local helper without issue.
- However, **Roblox Studio** failed with:
  `[Penpot Bridge] Cannot reach the local helper.`
- Testing directly in Studio's Command Bar revealed the hard blocker:
  ```lua
  print(game:GetService("HttpService"):GetAsync("[http://127.0.0.1:43129/manifest.json](http://127.0.0.1:43129/manifest.json)"))
  -- Error: Request to private/reserved IP addresses is not allowed