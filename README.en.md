<div align="center">

# AI Shoujo · AI少女桌宠

[中文](README.md) | **English** · [Website](https://xytong.github.io/AI_shoujo/?lang=en)

**Anime AI-chan desktop pets that turn to look at you and chat with you**

Claude Ojou-sama · GPT White Dragon · Gemini Kitty · Grok Mesugaki

[![Release](https://img.shields.io/github/v/release/XYTong/AI_shoujo?label=download&color=f0a35e)](https://github.com/XYTong/AI_shoujo/releases/latest)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-555)
[![License](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-555)](LICENSE)

![The four characters](docs/preview.png)

</div>

A desktop pet for Windows and Linux built from community "AI-chan" art: anime girls personifying the big AI models. Four characters live on your desktop as Live2D-style animated figures. They breathe, blink, move their lips while talking, and turn their heads and eyes toward your mouse. Hook them up to Claude, ChatGPT, DeepSeek, Qwen, Kimi, Zhipu GLM, Gemini, Ollama and more: each girl answers in her own persona, changes expression as she talks, and remembers what you told her.

> The characters, personas and in-app text are in Chinese. The UI has no English translation yet; chatting in English works with any model.

**Highlights**

- 🎀 **Four AI-chans**: Claude Ojou-sama (elegant and bookish, a little tsundere), GPT White Dragon (calm dragon girl, stubborn and dramatic), Gemini Kitty (curious, scatterbrained star-cat girl) and Grok Mesugaki (sharp-tongued blonde vampire brat). Each has her own persona, lines, chat history and long-term memory.
- 👀 **Eyes that follow you**: AI-separated layers let the head, bangs and pupils turn toward the cursor with depth parallax.
- 💬 **AI chat**: use a Claude subscription (no API key needed) or any major LLM API; replies come with matching expressions and gestures.
- 😊 **Lots of expressions**: 8+ per character, and over 100 expression and action images for Claude Ojou-sama.
- 🪶 **Lightweight and always there**: transparent click-through window, tray icon, start at login, Ctrl+Alt+D to open the chat box.

## Download

Get the latest version from [Releases](https://github.com/XYTong/AI_shoujo/releases/latest):

| System | File |
|---|---|
| Windows (recommended) | `AI-Shoujo-<version>-win-x64-setup.exe`: installer |
| Windows (no install) | `AI-Shoujo-<version>-win-x64-portable.exe` |
| Debian / Ubuntu | `ai-shoujo_<version>_amd64.deb`: `sudo apt install ./ai-shoujo_<version>_amd64.deb` |
| Other Linux | `AI-Shoujo-<version>-linux-x86_64.AppImage`: `chmod +x`, then run it |

The packages are not code-signed. If Windows SmartScreen says "unknown publisher" on first launch, click "More info → Run anyway".
On Linux the transparent window needs a compositing desktop (GNOME and KDE have one by default).

## How it moves

The source art is flat, single images, so it can't be turned into a real Live2D model directly (a .moc3 needs the art split into layers and rigged by hand in Cubism Editor). Instead, WebGL mesh deformation gives a similar feel, and the idle poses are split into layers by AI:

- **Layered idle poses**: [See-through](https://github.com/shitagaki-lab/see-through) (SIGGRAPH 2026) splits a single image into about 20 layers: back hair, hair accessories, face, eye whites, pupils, lashes, brows, mouth, bangs, clothes, skirt, legs and so on, and inpaints the hidden parts. Each layer is drawn as its own mesh with its own motion parameters.
- **Gaze following**:
  - **Layered poses**: when the head turns toward the cursor, bangs, features, face, ears and back hair shift by different amounts depending on depth (parallax), so it reads as a real head turn. Pupils move separately inside the eye whites, get there before the head does, and are clipped to the eye. The body turns a little too.
  - **Other single-image poses**: the whole head rotates slightly around the neck as one piece, with no local stretching, so the face never warps.
- **Mesh deformation**: the image sits on a 40×96 grid deformed by region: the head turns around the neck, the chest rises and falls with breathing, hair and skirt sway. Layered and single-image poses share the same deformation, so breathing, motions and leg length match exactly.
- **Spring physics**: hair and skirt are two damped springs; they swing when she moves or you drag the window, then settle.
- **Long legs**: full-body looks stretch everything below the waist: the skirt a little, the legs more, socks and shoes unchanged. 1.3× by default, adjustable from 1.0 to 1.5 in settings. The build script detects the legs in each image automatically.
- **Blinking and lip-sync**: expressions in one art set are close but not pixel-aligned. The build script aligns the "eyes closed" and "mouth open" images to each expression with OpenCV ECC, then cuts out eye and mouth patches with feathered masks. At runtime the patches deform together with the base image, so she blinks and her mouth moves while she talks. In layered poses the patches are separate layers that move with the face.
- **Expression changes**: a crossfade between two images.
- **Motions**: 14 procedural motions (nod, head shake, head tilt, hop, bow, sway, shiver, stretch…), plus special action images from the art sets (drinking tea, hugging a whale…).

Already layered: the "calm" and "smile" images of each character's default look (the two used while idle), and Claude Ojou-sama's hands-behind-back smile in the "Full body" look. Other expressions and action images are still single images.

## Characters

Switch from right-click → 角色 (Characters), or the Characters section of the settings panel:

- **Claude Ojou-sama (Claude大小姐)**: default look "原设·纹章书" (standing with her crest book; 8 expressions plus covered-mouth laugh, flowers, reading, waving and reading a letter). Three more looks, "Full body", "Galgame sprite" and "Bust", with 100+ expressions and actions.
- **GPT White Dragon (GPT白龙娘)**: white dragon gown, 5 poses.
- **Gemini Kitty (Gemini猫猫)**: default look "Live2D·星芒" (a Live2D-style model that turns her head, with 19 expressions and mouth shapes that follow each syllable). Also has the "Front · all expressions" look and 4 poses in her original star outfit.
- **Grok Mesugaki (Grok雌小鬼)**: gothic dress, 4 poses.

GPT and Grok default to the "Front · all expressions" look (the 8 expressions from their character sheets); the gallery poses remain as optional looks. See [CREDITS.md](CREDITS.md) for where the art comes from. The names are the ones most commonly used online.

**Expressions only map to real art**: each look's `emotions` lists only images whose face really shows that expression. The AI prompt and the right-click Expressions menu offer only the expressions the current look has; several expressions on one image share one menu entry. When a line or the AI asks for one that's missing, she keeps her current face instead of borrowing an unrelated image.

Each character keeps her own persona, AI service, look, chat history and long-term memory. The first time you switch to a new character she uses your current AI settings (except GPT, who uses the ChatGPT app if it is installed); after that you can set them separately (for example an OpenAI key just for GPT). Data files are separate too: Claude uses `history.json` and `memory.json`, the others `history-<character>.json` and `memory-<character>.json`.

## Running from source

Needs Node.js 20+. `assets/` already holds the built art, so a fresh clone runs directly:

```powershell
npm install
node node_modules/electron/install.js
npm start
```

### Rebuilding the assets (optional)

Only needed if you change the art or the build scripts. Needs Python 3 with Pillow (OpenCV for the blink/mouth patches and the expression transplant).
Clone the art repos listed in [CREDITS.md](CREDITS.md) next to this project, or point the `AI_SHOUJO_SOURCES` environment variable at the folder that holds them:

```powershell
python -m pip install pillow opencv-python-headless
python scripts/transplant_faces.py   # transplant sheet expressions onto full-body art, into art/transplant/
python scripts/build_assets.py       # convert to webp in assets/ and write manifest.json
```

Source images are never modified. Rebuilding keeps the layer data already in `manifest.json`. `art/` holds intermediate files and is not committed.

### Layering a new pose (optional)

Needs a local See-through install (NVIDIA GPU; with 16 GB VRAM add `--group_offload`; about 6 minutes per image).
Close games and other VRAM-hungry programs first: once VRAM spills into shared memory it gets dozens of times slower. `tools/see-through/` has a one-image-per-process batch script and a patch that lowers peak VRAM:

```powershell
# 1. In the See-through repo (images in workspace/batch_input), producing <name>.psd and <name>.psd.json
python run_each.py          # copy tools/see-through/run_each.py into the See-through root; one process per image, with a time limit
# 2. Back in this project, import as pet layers: --skin look, --pose image name in the manifest, --src the image fed to See-through
<see-through>/.venv/Scripts/python.exe scripts/build_layers.py <name>.psd --skin claude_noble --pose book_calm --src <image>
```

What `build_layers.py` does:
- **Reprojects onto the original**: every visible pixel takes the original image's colour, so at rest it looks exactly like the original, just as sharp.
- **Fixes feature order**: depth estimation sometimes puts lashes or brows under the eye whites; they are reordered to a fixed order.
- **Trims excess inpainting**: inpainted areas far from anything visible, which no head turn would reveal, are removed.
- **Writes the assets**: layers go to `assets/layers/`, motion parameters into `manifest.json`.

## Packaging and releases

```powershell
npm run dist:win     # Windows installer + portable
npm run dist:linux   # .deb + AppImage (build on Linux)
```

Output goes to `dist/`. Official releases aren't built locally: bump the version in `package.json`, add a section to `CHANGELOG.md`, and push a `v<version>` tag.
GitHub Actions builds on Windows and Ubuntu, then creates the Release with the packages and SHA256 checksums attached.

```powershell
git tag v1.0.0
git push origin v1.0.0
```

## Usage

| Action | Effect |
| --- | --- |
| Click her | Different reactions per spot: head pat, poke her cheek, hold her hand, brush her skirt, touch wings / tail… Quick clicks are merged. With an AI set up, the AI replies in character; otherwise she uses built-in lines (can be turned off in settings) |
| Drag | Move her (her hair swings) |
| Input box at her feet | Type to chat, Enter to send; while she replies the button turns into ■, click to stop (always shown by default; turn off in the right-click menu or settings) |
| Double-click / Ctrl+Alt+D | Focus the input box; with the always-on box turned off, double-click opens it |
| Ctrl + mouse wheel | Resize |
| Right-click | Menu: expressions, motions, special actions, outfits, size, settings… |
| Tray icon | Click to show her, double-click to open the chat log |

Transparent areas let the mouse through, so she never blocks clicks on your desktop or other windows.

## Connecting an AI

Right-click → 设置（AI 模型 / API） (Settings):

- **Claude subscription (default, no API key)**: for a Claude Pro / Max subscription without API credits. The app runs your local Claude Code (`claude -p`) to chat on your subscription, with no tools, no MCP and none of your Claude Code settings. It looks for `claude` in this order: the path set in settings, PATH, `%USERPROFILE%\.local\bin`, and the Claude Code bundled with the Claude desktop app. Log in once before first use:

  ```powershell
  claude auth login --claudeai
  ```

  If `claude` isn't on PATH, log in with the one bundled with the desktop app:

  ```powershell
  & (Get-ChildItem "$env:LOCALAPPDATA\Claude-Data\*\claude-code\*\*\claude.exe" | Sort-Object LastWriteTime | Select-Object -Last 1).FullName auth login --claudeai
  ```

  Leave the model empty for your account's default, or enter `sonnet`, `opus` or `haiku`. Chatting uses your subscription's usage, shared with claude.ai. Each message starts `claude` once, so the first word arrives about a second later than with the API.
- **ChatGPT account (no API key)**: chats with the account signed in to the ChatGPT desktop app (or Codex) on this computer; GPT White Dragon uses it by default. The app runs the local `codex app-server` with every tool turned off, none of your MCP servers, and nothing saved to your ChatGPT history. It looks for `codex` in this order: the path set in settings, PATH, `~/.local/bin`, and the one bundled with the ChatGPT desktop app. Leave the model empty to follow ChatGPT's default, or click 获取模型列表 (Fetch models) to pick one. Chatting uses your account's Codex usage.
- **Anthropic API**: enter an Anthropic API key, or leave it empty to use the `ANTHROPIC_API_KEY` environment variable or credentials from `ant auth login`. Default model `claude-opus-5-5` with effort `low` for snappier replies. With the official endpoint, server-side refusal fallbacks are turned on.
- **Other models**: DeepSeek, Qwen, Kimi, Zhipu GLM, Gemini, OpenRouter and Ollama all go through the OpenAI-compatible API. Pick a provider, enter the key, click 获取模型列表 (Fetch models) and choose one. 自定义 (Custom) takes any OpenAI-compatible endpoint.

API keys are encrypted with Electron safeStorage: DPAPI on Windows, the system keyring (GNOME Keyring / KWallet) on Linux. Without a keyring, Electron can only obfuscate them, so treat the data folder as sensitive in that case.

AI replies start with an `[expression|motion]` tag such as `[smile|nod]`. The app turns the tag into an expression and a motion and doesn't display it.

The default Claude persona draws on the community canon from the Moegirlpedia "Claude娘" entry: birthday March 14, honour student from a noble family, literary girl, pet Clawd, best friends with 大肥鱼 (DeepSeek-chan), and so on. Jokes that don't fit a gentle desktop pet were left out. Personas can be edited in settings.

## Memory

- **Chat history**: saved in the data folder (`%APPDATA%\Claude大小姐桌宠` on Windows, `~/.config/Claude大小姐桌宠` on Linux) as `history.json`, kept across restarts, up to the last 400 messages. Each request includes the last 20 turns.
- **Long-term memory**: as older turns fall out of those 20, every ~8 turns the model condenses them in the background into a short note (up to 500 characters) in `memory.json`, which goes into the system prompt from then on. It keeps only what will matter later, like how to address you, your likes, what you're up to, and promises, and skips small talk and one-off questions.
- **Extra cost**: a few hundred tokens of notes per message, plus one condensing request about every 8 turns: roughly 10% more in total. On a Claude subscription it counts against your plan's usage, with no extra charge.
- In 设置 → 长期记忆 (Settings → Long-term memory) you can view, edit, condense now or clear the notes, or turn the feature off. Clearing the chat log on the 对话 (Chat) page clears long-term memory too.

## Reliability

- Single instance: launching again doesn't open a second pet; the running one says hello instead
- Auto-reload when the renderer crashes or hangs
- Recovers from lost WebGL contexts; falls back to Canvas2D when WebGL is unavailable
- Config files are written atomically with a backup, and fall back automatically if corrupted
- After monitor changes or resolution changes she's pulled back into view
- Logs are in `logs/main.log` in the data folder, next to the config and chat history

## Debugging environment variables

- `PET_USER_DATA`: use a different data folder, leaving your normal config and history untouched
- `PET_SNAPSHOT_DIR`: play a scripted run of expressions, motions and gaze following, saving screenshots to this folder (see `src/main/devshot.js`)
- `PET_SNAPSHOT_CHAT=1`: add one AI chat round to the screenshot script
- `PET_SNAPSHOT_PANEL=1`: open the settings panel and capture the long-term memory section
- `PET_SNAPSHOT_CHAR=gpt`: switch to this character before taking screenshots
- `PET_SNAPSHOT_TOUCH=1`: export the click-region map (`regions.json`), then simulate a head pat, a body poke and three quick cheek pokes, with screenshots
- `PET_SNAPSHOT_WELCOME=1`: with a fresh `PET_USER_DATA`, capture the first-run welcome page, then simulate clicking "去填 Key" (enter a key) and capture again
- `PET_SNAPSHOT_LOOK=1`: gaze test only: stay in the idle pose, put the cursor left, right, up and down for one shot each, then burst-capture blinking and lip-sync

### The "Front · all expressions" looks of the other three

`scripts/transplant_faces.py` transplants the 8 expressions from the ai-chan-sheets character sheets (smile, calm, surprised, shy, puffed cheeks, closed-eye smile, serious, aggrieved)
onto the front full-body view from the same sheet set (same camera and face shape, so eye spacing and size match naturally), removes the white background and generates blink/talk patches:

```
python scripts/transplant_faces.py          # output in art/transplant/<character>/
python scripts/build_assets.py              # packs them into the gpt_front / gemini_front / grok_front looks
```

The front views go in `art/fronts/`. Each part (left eye, right eye, mouth, cheeks) gets its own similarity transform, and the mouth is centred horizontally on the "calm" mouth
(some sheet expressions draw it off to one side). Pasting onto tilted or 3/4-view gallery art was tried and dropped: eye spacing and mouths never lined up.

## Credits and license

The whole repository (code and art) is released under [CC BY-NC-SA 4.0](LICENSE): share and adapt freely, with attribution, non-commercially, and under the same license.
The original character designs are by the artist ZipZipPipe (胖次狐); the art comes from opsCar/claude-daxiaojie-assets, yqydy/dsh-whale-galgame, sus66618/ai-girls-gallery and lmy414/ai-chan-sheets. See [CREDITS.md](CREDITS.md).

Code written by Claude Ojou-sama (Claude Code).

This is a fan work, not affiliated with Anthropic, OpenAI, Google or xAI. Claude, GPT, Gemini and Grok are trademarks of their respective companies.
