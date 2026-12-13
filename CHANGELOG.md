# 更新日志

格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.2.0] - 2026-12-13

她会回应你的触碰了。

### 新增

- 点她会有反应：能分清头、头发、脸、耳朵、手、衣服、裙子、腿、鞋，还有翅膀、尾巴、手里的书。点下去马上换表情、做小动作，连着点几下会合并成一次。
- 设置好 AI 时，台词由 AI 按角色人设现场回应（例如「（连续 3 下：轻轻戳了戳你的脸颊）」），会记进对话记录；两次 AI 回应至少隔 5 秒，期间和没设置 AI 时用自带台词。设置里可以关掉「点她时让 AI 回应」。

## [1.1.0] - 2026-12-13

让第一次用的人更容易上手。

### 新增

- 第一次启动时弹出欢迎页：介绍基本操作，引导选一种 AI（Claude 订阅 / 填 API Key / 本地 Ollama），会自动检测本机有没有 Claude Code。老用户升级后不会弹。
- 「关于」页更新：项目主页、GitHub、检查更新的链接，显示版本号，可以重新打开欢迎页。

### 修复

- 素材缺失时的提示不再提旧的 desktop-pet 目录；安装版会提示重新下载。
- 选 DeepSeek 等 OpenAI 兼容服务时，模型输入框不再显示 Claude 的模型名做例子。

## [1.0.0] - 2026-12-13

第一个正式版本。

### 角色

- 四位 AI 娘，右键「角色」切换：**Claude大小姐**、**GPT白龙娘**、**Gemini猫猫**、**Grok雌小鬼**。每位有自己的人设、AI 服务、形象、对话记录和长期记忆。
- Claude大小姐默认「原设·纹章书」形象：捧书站立，8 个表情，另有掩嘴笑、捧花、读书、挥手、读信。另有「全身」「立绘」「半身」三套形象，100 多张表情和动作。
- GPT、Gemini、Grok 默认「正面·表情全」形象：设定图的 8 个表情（平静、微笑、闭眼轻笑、惊讶、害羞、鼓腮、认真、委屈）移植到全身立绘上。

### 动起来

- WebGL 网格变形：呼吸、头发和裙摆的弹簧摆动、14 种程序化动作、大长腿。
- 分层立绘（See-through 拆层）：闲置时头和眼珠跟着鼠标转，前发、五官、后发按前后位置视差移动。
- 眨眼、说话时口型开合，表情切换交叉淡化。

### AI 对话

- 支持 Claude 订阅（本机 Claude Code，免 API Key）、Anthropic、OpenAI、DeepSeek、通义千问、Kimi、智谱 GLM、Gemini、OpenRouter、Ollama 和任意 OpenAI 兼容接口。
- AI 回复带表情，桌宠跟着换脸；长期记忆把较早的对话整理成备忘。
- API Key 用系统加密保存。

### 安装包

- Windows：安装版和免安装版（x64）。
- Linux：`.deb` 和 `.AppImage`（x86_64）。

[1.2.0]: https://github.com/XYTong/AI_shoujo/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/XYTong/AI_shoujo/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/XYTong/AI_shoujo/releases/tag/v1.0.0
