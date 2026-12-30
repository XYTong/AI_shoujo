# 素材来源与署名

本仓库是社区 AI 娘的非商业同人作品，整体按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans) 发布（见 [LICENSE](LICENSE)）。
`assets/` 里的图片是从下面这些素材库转换、缩放、拆层或合成得到的衍生作品；原作的著作权归各自作者，使用时请一并遵守原作的协议。

## 角色形象

四位角色（Claude娘、GPT娘、Gemini娘、Grok娘）的原始形象和设定来自画师 **ZipZipPipe（胖次狐）**（https://space.bilibili.com/4168597 ），著作权归原作者。

## 素材库

| 来源 | 用在哪里 | 协议 |
|---|---|---|
| [opsCar/claude-daxiaojie-assets](https://github.com/opsCar/claude-daxiaojie-assets)（Claude大小姐的日记本） | `assets/full`、`assets/stand`、`assets/bust`（Claude大小姐的「全身」「立绘」「半身」形象）、程序图标 | CC BY-NC-SA 4.0 |
| [yqydy/dsh-whale-galgame](https://github.com/yqydy/dsh-whale-galgame) | `assets/claude_noble`：捧纹章书站立的透明底立绘（`claude-zipzippipe.webp`），也是这套形象 8 个表情的底图 | 图片 CC BY-NC-SA 4.0 |
| [sus66618/ai-girls-gallery](https://github.com/sus66618/ai-girls-gallery) | `assets/gpt_full`、`assets/gemini_full`、`assets/grok_full`；`assets/claude_noble` 里的掩嘴笑、读书、挥手、捧花、读信 | 整理者新增的生成作品可自由使用；原始角色形象依原作者权利 |
| [lmy414/ai-chan-sheets](https://github.com/lmy414/ai-chan-sheets) | 设定图的 8 个表情和正面三视图：`assets/*_front` 三套「正面·表情全」形象，以及移植到 `assets/claude_noble` 上的表情 | CC BY-NC-SA 4.0 |

## Live2D 模型和播放器

- **Gemini猫猫「Live2D·星芒」**（`assets/gemini_live/gemini.p2lrt`）：立绘、分层补图、眼睛和嘴型由 GPT 的图像生成按参考图重新绘制；角色原设定来自 ZipZipPipe（胖次狐），参考的设定图来自 ai-chan-sheets（CC BY-NC-SA 4.0）。对齐、拆层和绑定由本项目完成，绑定工具是 [PSD2Live](https://github.com/tsunehimatoi/psd2live) 4.1.4（编辑器为 GPL-3.0，只作为独立工具使用，不包含在本仓库里）。
- **播放器** `src/renderer/p2l/`：来自 PSD2Live 的运行时，MIT 许可，见 [LICENSE](src/renderer/p2l/LICENSE) 和 [THIRD_PARTY_NOTICES.md](src/renderer/p2l/THIRD_PARTY_NOTICES.md)。`p2l.js` 有一处修改：图片缩小显示时使用多级贴图，减少锯齿。

## 3D 模型

- **Gemini猫猫 3D**（[models/gemini](models/gemini/README.md)）：网格、骨骼、表情和物理由本项目的脚本生成，没有用 AI 生成的网格，也没有使用别人模型的网格或贴图。贴图和建模参考图由 GPT 的图像生成按设定图重新绘制；角色原设定来自 ZipZipPipe（胖次狐），设定图来自 ai-chan-sheets（CC BY-NC-SA 4.0）。模型沿用 CC BY-NC-SA 4.0，仅限非商业使用。

## 本项目自己做的部分

- **表情移植**：`scripts/transplant_faces.py` 把 ai-chan-sheets 设定图里的眼睛、嘴、两颊对齐后贴到全身立绘上（`*_front`、`claude_noble` 的 `book_*`）。
- **分层**：`assets/layers/` 是用 [See-through](https://github.com/shitagaki-lab/see-through)（代码 Apache-2.0，模型权重 OpenRAIL++）从上面的图拆出来、再由 `scripts/build_layers.py` 回投到原图的图层。
- **眨眼 / 口型贴片**：由同一套图的表情差分对齐裁出。
- 程序代码、人设文本、台词。

## 参考

- 分层动画参考了 grok-pet 里的 Anime2.5DRig（MIT）。
- 人设参考萌娘百科「Claude娘」条目、ai-girl-character-archive 收录的社区设定、cnmeme 的拟人梗条目。

## 声明

仅限非商业用途。这是同人作品，和 Anthropic、OpenAI、Google、xAI 官方没有关系；Claude、ChatGPT / GPT、Gemini、Grok 是各自公司的商标。
