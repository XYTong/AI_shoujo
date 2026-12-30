<div align="center">

# AI少女桌宠 · AI Shoujo

**中文** | [English](README.en.md) · [项目主页](https://xytong.github.io/AI_shoujo/)

**会转头看你、能陪你聊天的二次元 AI 娘桌面宠物**

Claude大小姐 · GPT白龙娘 · Gemini猫猫 · Grok雌小鬼

[![Release](https://img.shields.io/github/v/release/XYTong/AI_shoujo?label=%E4%B8%8B%E8%BD%BD&color=f0a35e)](https://github.com/XYTong/AI_shoujo/releases/latest)
![平台](https://img.shields.io/badge/%E5%B9%B3%E5%8F%B0-Windows%20%7C%20Linux-555)
[![协议](https://img.shields.io/badge/%E5%8D%8F%E8%AE%AE-CC%20BY--NC--SA%204.0-555)](LICENSE)

![四位角色](docs/preview.png)

</div>

用社区 AI 娘（AI 拟人化少女）立绘做的桌面宠物（桌宠），支持 Windows 和 Linux。四位角色站在桌面上陪你：Live2D 风格的动态立绘，会呼吸、眨眼、说话时动嘴，头和眼睛跟着鼠标转；可以接入 Claude、ChatGPT、DeepSeek、通义千问、Kimi、智谱 GLM、Gemini、Ollama 等大模型聊天，她会按自己的人设回话、换表情，还会记住你说过的事。

**亮点**

- 🎀 **四位 AI 娘**：Claude大小姐（知性优雅、偶尔傲娇）、GPT白龙娘（从容的白龙，嘴硬戏精）、Gemini猫猫（好奇跳跃的星芒猫娘）、Grok雌小鬼（毒舌金发吸血鬼），每位有自己的人设、台词、对话记录和长期记忆
- 👀 **视线跟随**：AI 拆分的分层立绘，头、刘海、眼珠按前后层次跟着鼠标转，有立体感
- 💬 **AI 聊天**：Claude 订阅（免 API Key）或各家大模型 API，回复时自动换表情、做动作
- 😊 **表情丰富**：每位 8 个以上表情，Claude大小姐还有 100 多张表情和动作图
- 🪶 **轻量常驻**：透明窗口、点击穿透、托盘图标、开机自启、快捷键 Ctrl+Alt+D 呼出对话

## 下载

到 [Releases](https://github.com/XYTong/AI_shoujo/releases/latest) 下载最新版：

| 系统 | 文件 |
|---|---|
| Windows（推荐） | `AI-Shoujo-<版本>-win-x64-setup.exe`：安装版 |
| Windows（免安装） | `AI-Shoujo-<版本>-win-x64-portable.exe` |
| Debian / Ubuntu | `ai-shoujo_<版本>_amd64.deb`：`sudo apt install ./ai-shoujo_<版本>_amd64.deb` |
| 其他 Linux | `AI-Shoujo-<版本>-linux-x86_64.AppImage`：`chmod +x` 后直接运行 |

安装包没有代码签名，Windows 第一次运行时如果提示「未知发布者」，点「更多信息 → 仍要运行」。
Linux 上透明窗口需要桌面有合成器（GNOME、KDE 默认都有）。

## 它是怎么“动”起来的

素材都是合成好的单张图，没法直接做成真正的 Live2D 模型（.moc3 要先拆分图层，再在 Cubism Editor 里手工绑定）。这里用 WebGL 网格变形实现相近的观感，常驻的待机姿势还用 AI 拆成了图层：

- **分层立绘（待机姿势）**：用 [See-through](https://github.com/shitagaki-lab/see-through)（SIGGRAPH 2026）把单张立绘自动拆成后发、头饰、脸、眼白、眼珠、睫毛、眉毛、嘴、前发、衣服、裙子、腿等约 20 个图层，被挡住的部分由模型补画。每层各画一张网格，带上自己的运动参数。
- **视线跟随**：
  - **分层姿势**：头转向鼠标时，前发、五官、脸、耳朵、后发按前后位置以不同幅度移动（视差），看起来像真的转头。眼珠在眼白里单独移动，比头先到位，超出眼白的部分会被裁掉。身体也跟着转一点。
  - **其他单图姿势**：仍然只把整个头部当作一个整体，绕脖子小角度旋转，不做局部拉伸，免得脸被拉变形。
- **网格变形**：立绘铺在 40×96 的网格上，按区域分别变形：头部绕脖子整体转动；胸口随呼吸起伏；头发和裙摆跟着摆动。分层和单图共用同一套变形，所以呼吸、动作、腿长完全一致。
- **弹簧物理**：头发和裙摆是两个阻尼弹簧，身体动作或者拖动窗口时会甩起来、再慢慢停下。
- **大长腿**：全身形象会把腰线以下按比例拉长：裙子稍微拉一点，腿拉得多一些，袜子和鞋保持原样。默认 1.3 倍，可以在设置里调（1.0～1.5）。腿的位置由构建脚本从每张图里自动检测。
- **眨眼和口型**：同一套立绘里不同表情的头部位置接近，但不逐像素对齐。构建脚本先用 OpenCV ECC 把“闭眼”“张嘴”的图仿射对齐到每张表情上，再用羽化遮罩切出眼睛和嘴巴，生成贴片。运行时贴片和底图一起变形，就能眨眼，说话时嘴巴也会开合（「全身」和「立绘」形象有）。分层姿势里，这两个贴片作为单独的图层跟着脸一起移动。
- **表情切换**：两张图交叉淡化。
- **动作**：点头、摇头、歪头、弹跳、鞠躬、摇摆、发抖、伸懒腰等 14 种程序化动作，另外还能播放素材库里的特别动作图（喝茶、抱鲸鱼……）。

已经拆好图层的：四位角色默认形象的「平静」和「微笑」（闲置时就是这两张），以及 Claude大小姐「全身」形象的背手微笑。其他表情和动作图还是单图。

## 角色

右键 →「角色」（或设置面板里的「角色」）可以切换：

- **Claude大小姐**：默认「原设·纹章书」（捧书站立，8 个表情 + 掩嘴笑、捧花、读书、挥手、读信），另有「全身」「立绘」「半身」三套，100 多张表情和动作。
- **GPT白龙娘**：白龙礼服，5 个姿势。
- **Gemini猫猫**：默认「Live2D·星芒」（Live2D 模型，能转头，19 种表情，嘴型跟着读音变），另有「正面·表情全」和星芒原设定服装的 4 个姿势。
- **Grok雌小鬼**：哥特礼服，4 个姿势。

GPT、Grok 默认用「正面·表情全」形象（设定图的 8 个表情），原来图库里的姿势留作可选形象。素材来源见 [CREDITS.md](CREDITS.md)。名字用的是网上最常见的叫法。

**表情只对应真有的图**：每个形象的 `emotions` 只写脸上确实是这个表情的图。AI 的提示词和右键「表情」菜单只列出当前形象有的表情；同一张图的几个表情在菜单里合成一项。台词或 AI 用到没有的表情时，保持现在的样子，不拿别的图凑数。

每个角色各自保存人设、AI 服务、形象、对话记录和长期记忆。第一次切到新角色时，AI 服务沿用当前的设置（GPT白龙娘例外：本机装了 ChatGPT 时默认用它），之后可以在设置里单独改（比如给 Grok雌小鬼 配别的 Key）。数据文件也分开：Claude 用 `history.json` 和 `memory.json`，其他角色用 `history-<角色>.json` 和 `memory-<角色>.json`。

## 运行（开发模式）

需要 Node.js 20+。`assets/` 里已经是构建好的素材，克隆下来直接就能跑：

```powershell
npm install
node node_modules/electron/install.js
npm start
```

### 重新生成素材（可选）

只有改了素材或者构建脚本才需要。需要 Python 3（带 Pillow；OpenCV 用来生成眨眼、口型贴片和表情移植），
还要把 [CREDITS.md](CREDITS.md) 里列的素材库克隆到和本项目同一个上级目录下（也可以用环境变量 `AI_SHOUJO_SOURCES` 指定它们所在的目录）：

```powershell
python -m pip install pillow opencv-python-headless
python scripts/transplant_faces.py   # 设定图表情移植到全身图，输出到 art/transplant/
python scripts/build_assets.py       # 转成 webp 放进 assets/，生成 manifest.json
```

源图片不会被改动。重新生成时，`manifest.json` 里已有的分层数据会保留。`art/` 是中间文件，不进仓库。

### 给新姿势拆图层（可选）

拆层需要本地装好 See-through（NVIDIA 显卡，16 GB 显存要加 `--group_offload`，一张图约 6 分钟）。
跑之前先关掉游戏等占显存的程序，显存一旦溢出到共享内存会慢几十倍。`tools/see-through/` 里有逐张拆层的脚本和一个降低显存峰值的补丁：

```powershell
# 1. 在 See-through 仓库里拆层（把要拆的图放进 workspace/batch_input），得到 <名字>.psd 和 <名字>.psd.json
python run_each.py          # tools/see-through/run_each.py 复制到 See-through 根目录；每张一个进程、限时
# 2. 回到本项目，导入成桌宠图层：--skin 形象，--pose manifest 里的图片名，--src 喂给 See-through 的原图
<see-through>/.venv/Scripts/python.exe scripts/build_layers.py <名字>.psd --skin claude_noble --pose book_calm --src <原图>
```

`build_layers.py` 会做这些事：
- **回投到原图**：每个可见像素都用原图的颜色，所以静止时和原图完全一样，清晰度也不变。
- **重排五官顺序**：深度估计偶尔会把睫毛、眉毛排到眼白下面，这里按固定顺序重排。
- **裁掉多余补画**：远离可见区域、转头也露不出来的补画内容会去掉。
- **写入素材**：图层存到 `assets/layers/`，运动参数写进 `manifest.json`。

## 打包和发版

```powershell
npm run dist:win     # Windows 安装版 + 免安装版
npm run dist:linux   # .deb + AppImage（要在 Linux 上打）
```

生成的文件在 `dist/` 里。正式发版不用本地打：改好 `package.json` 的版本号和 `CHANGELOG.md`，推一个 `v<版本>` 标签，
GitHub Actions 会在 Windows 和 Ubuntu 上分别打包，建好 Release 并附上安装包和 SHA256 校验和。

```powershell
git tag v1.0.0
git push origin v1.0.0
```

## 使用

| 操作 | 效果 |
| --- | --- |
| 单击她 | 按部位有不同反应：摸头、戳脸、牵手、碰到裙摆、摸翅膀 / 尾巴……连点会合并。设置好 AI 时由 AI 按人设回应，否则用自带台词（设置里可关） |
| 按住拖动 | 移动位置（头发会甩起来） |
| 脚下的输入框 | 打字聊天，回车发送；她回复时按钮变成 ■，点一下停止（默认常驻，可在右键菜单或设置里关掉） |
| 双击 / Ctrl+Alt+D | 把光标放进输入框；关掉常驻时，双击才会弹出输入框 |
| Ctrl + 滚轮 | 缩放 |
| 右键 | 菜单：表情、动作、特别动作、换装、大小、设置…… |
| 托盘图标 | 单击显示，双击打开对话记录 |

透明的地方鼠标会直接穿透，不影响点击桌面和其他窗口。

## 连接 AI

右键 →「设置（AI 模型 / API）」：

- **Claude 订阅（默认，免 API Key）**：有 Claude Pro / Max 订阅、但没买 API 额度时用这个。程序会调用本机的 Claude Code（`claude -p`），用你的订阅账号聊天：不给任何工具，不加载 MCP，也不读你的 Claude Code 设置。它会按以下顺序查找 claude：设置里填的路径、PATH、`%USERPROFILE%\.local\bin`、Claude 桌面版自带的 Claude Code。第一次用之前要登录一次：

  ```powershell
  claude auth login --claudeai
  ```

  如果 PATH 里没有 `claude`，可以用桌面版自带的那个登录：

  ```powershell
  & (Get-ChildItem "$env:LOCALAPPDATA\Claude-Data\*\claude-code\*\*\claude.exe" | Sort-Object LastWriteTime | Select-Object -Last 1).FullName auth login --claudeai
  ```

  模型留空就用账号的默认模型，也可以填 `sonnet`、`opus`、`haiku`。聊天会占用订阅的用量额度，和 claude.ai 共用。每句话都要启动一次 claude，所以第一个字会比直接用 API 晚 1 秒左右。
- **ChatGPT 账号（免 API Key）**：用本机 ChatGPT 桌面版（或 Codex）里登录的账号聊天，GPT白龙娘默认用它。程序会调用本机的 `codex app-server`：关掉所有工具，不加载你配置的 MCP，也不会存进 ChatGPT 的聊天记录。查找顺序：设置里填的路径、PATH、`~/.local/bin`、ChatGPT 桌面版自带的 codex。模型留空就跟随 ChatGPT 的默认，也可以点「获取模型列表」选一个。聊天会占用账号的 Codex 用量。
- **Anthropic API**：填 Anthropic API Key；也可以留空，程序会读取环境变量 `ANTHROPIC_API_KEY` 或 `ant auth login` 登录后的凭据。默认模型 `claude-opus-5-5`，思考深度（effort）默认 `low`，聊天时回复更快。使用官方地址时，会开启服务端的拒答兜底（refusal fallbacks）。
- **其他模型**：DeepSeek、通义千问、Kimi、智谱 GLM、Gemini、OpenRouter、Ollama 都走 OpenAI 兼容接口。选服务商、填 Key，点「获取模型列表」选一个模型即可。「自定义」可以填任意 OpenAI 兼容地址。

API Key 通过 Electron safeStorage 加密保存在本机：Windows 用 DPAPI；Linux 用系统钥匙串（GNOME Keyring / KWallet），没有钥匙串时 Electron 只能做简单混淆，这时请把数据目录当作敏感文件看待。

AI 回复开头会带 `[表情|动作]` 标签，例如 `[smile|nod]`。程序把标签解析成表情和动作，标签本身不会显示出来。

默认人设参考了萌娘百科「Claude娘」条目里的社区设定，包括生日 3 月 14 日、名门优等生、文学少女、宠物 Clawd、和大肥鱼是闺蜜等。封号梗、邪教圣女这类不适合温柔桌宠的部分没有采用。人设可以在设置里修改。

## 记忆

- **对话记录**：存在数据目录（Windows 是 `%APPDATA%\Claude大小姐桌宠`，Linux 是 `~/.config/Claude大小姐桌宠`）的 `history.json`，重启不会丢，最多保留最近 400 句。每次聊天带上最近 20 轮。
- **长期记忆**：滑出这 20 轮的旧对话，每攒够约 8 轮，就在后台让模型整理成一小段备忘（最多 500 字），存在 `memory.json`，以后每次聊天都放进系统提示。备忘只记以后用得上的事，比如称呼、喜好、近况、约定，寒暄和一次性的问答不记。
- **额外消耗**：每句话多带几百 token 的备忘，另外大约每 8 轮多一次整理请求。合起来比不开多 10% 左右。用 Claude 订阅时占的是订阅额度，不另外花钱。
- 在「设置 → 长期记忆」里可以查看、修改、立即整理或清空备忘，也可以关掉这个功能。在「对话」页清空记录时，长期记忆也会一起清空。

## 稳定性

- 单实例：重复启动时不会多开，而是让已有的那只打个招呼
- 渲染进程崩溃或卡死后自动重载
- WebGL 上下文丢失后自动恢复；WebGL 不可用时退回 Canvas2D
- 配置文件原子写入并保留备份，文件损坏时自动回退
- 显示器插拔或分辨率变化后，会把她拉回屏幕可见范围
- 日志在数据目录的 `logs/main.log`，配置和聊天记录也在这个目录里

## 调试用的环境变量

- `PET_USER_DATA`：使用另一个配置目录，不影响平时的配置和聊天记录
- `PET_SNAPSHOT_DIR`：按脚本依次播放表情、动作、视线跟随，并把截图保存到这个目录（见 `src/main/devshot.js`）
- `PET_SNAPSHOT_CHAT=1`：截图脚本里再加一轮 AI 对话
- `PET_SNAPSHOT_PANEL=1`：打开设置面板，截一张「长期记忆」区域
- `PET_SNAPSHOT_CHAR=gpt`：启动后先切到这个角色再截图
- `PET_SNAPSHOT_TOUCH=1`：导出点击部位划分（`regions.json`），再模拟摸头、戳身体、连戳脸三下并截图，用来测点她的反应
- `PET_SNAPSHOT_WELCOME=1`：配合一个全新的 `PET_USER_DATA`，截第一次启动弹出的欢迎页，再模拟点「去填 Key」截一张
- `PET_SNAPSHOT_LOOK=1`：只测视线：停在待机姿势，鼠标依次放到左、右、上、下各截一张，再连拍抓眨眼和说话时的口型

### 三位 AI 娘的「正面·表情全」形象

`scripts/transplant_faces.py` 把 ai-chan-sheets 设定图里的 8 个表情（自然微笑、平静、惊讶、害羞、鼓腮、闭眼轻笑、认真、委屈）
移植到同一套设定图的正面全身图上（同机位、同脸型，所以眼距和大小天然对得上），并抠掉白底、生成眨眼 / 说话贴片：

```
python scripts/transplant_faces.py          # 输出到 art/transplant/<角色>/
python scripts/build_assets.py              # 打包成 gpt_front / gemini_front / grok_front 皮肤
```

正面原图放在 `art/fronts/`。每个部位（左眼、右眼、嘴、两颊）单独做相似变换，嘴按「平静」的嘴对齐水平位置
（设定图里有的表情嘴画得偏一边）。之前试过贴到图库里歪头 / 侧脸的立绘上，眼距和嘴都对不上，已放弃。

## 署名与协议

整个仓库（代码和素材）按 [CC BY-NC-SA 4.0](LICENSE) 发布：可以自由转载、修改，但要署名、不能商用，改编作品也要用同样的协议。
角色原始形象来自画师 ZipZipPipe（胖次狐），素材来自 opsCar/claude-daxiaojie-assets、yqydy/dsh-whale-galgame、sus66618/ai-girls-gallery、lmy414/ai-chan-sheets，详见 [CREDITS.md](CREDITS.md)。

代码由 Claude大小姐（Claude Code）编写。

这是同人作品，和 Anthropic、OpenAI、Google、xAI 官方没有关系；Claude、GPT、Gemini、Grok 是各自公司的商标。
