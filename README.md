# If No Jesus (`假如沒有耶穌`) — 7-Round Classroom Life Simulation

A single-file offline HTML classroom simulation game designed for Hong Kong S1 religious studies classes (projector-based whole-class play in Chrome fullscreen).

## Quick Start
1. Open [`dist/if-no-jesus-game.html`](dist/if-no-jesus-game.html) directly in Chrome (100% offline, zero external dependencies).
2. Press `F11` (or macOS fullscreen) to project on a 16:9 screen (`1280×720` or `1920×1080`).
3. Switch between **Version 1 (平行香港版)** and **Version 2 (Zero Second Chances / 中英雙語共融版)** on the title screen or corner toggle.

## Project Structure
- `dist/if-no-jesus-game.html` — Ready-to-play single-file offline build (CSS, JS, Web Audio, and compressed Base64 anime illustrations embedded).
- `src/game.html` — Source HTML/CSS/JS template.
- `data/game_data.json` — Complete 7-round scripts, stat effects, endings, and dark-mode reflection prompts for both versions.
- `prompts/gflow_image_prompts.json` — Prompts used with `gflow-cli` to generate the 15 anime illustrations.
- `assets/images/` — Generated 16:9 anime illustrations (`cover.png`, `v1_r1.png`–`v1_r7.png`, `v2_r1.png`–`v2_r7.png`).
- `scripts/` — Image generation (`generate_images.py`), single-HTML bundler (`build.py`), and browser QA (`qa.py`).
- `TEACHER_GUIDE.md` — 30-minute classroom facilitation guide and keyboard shortcut cheat sheet.

## Keyboard Shortcuts
- `1` / `2` — Choose Option A / Option B
- `Space` / `Enter` — Start / Next round
- `Z` — Undo last choice
- `T` — Start / pause 15-second discussion timer
- `M` — Mute / unmute Web Audio SFX
