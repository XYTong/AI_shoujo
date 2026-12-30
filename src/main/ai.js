// AI 对话：Anthropic Claude（官方 SDK）+ 任意 OpenAI 兼容接口（DeepSeek / 通义 / Kimi / GLM / Gemini / Ollama ...）
const Anthropic = require("@anthropic-ai/sdk");
const OpenAI = require("openai");
const path = require("path");
const { EMOTIONS, MOTIONS } = require("../shared/vocab");
const { streamClaudeCode, friendlyClaudeCodeError, findClaude } = require("./claude-cli");
const { streamCodex, listCodexModels, friendlyCodexError } = require("./codex-cli");

// 走本机程序的账号登录，模型可以留空（用账号默认的）
const LOCAL_LOGIN = new Set(["claude-code", "codex"]);

// 这些模型支持服务端拒答兜底（refusal fallbacks），只在官方地址时开启
const FALLBACK_MODELS = new Set(["claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5"]);

function buildSystem(cfg, memory = "", emotions = null) {
  const now = new Date();
  // 只列出当前形象真有图的表情，免得 AI 选了一个没有对应表情的标签
  const emo = (emotions && emotions.length ? emotions.filter((e) => e in EMOTIONS) : Object.keys(EMOTIONS)).join(", ");
  const mot = Object.keys(MOTIONS).join(", ");
  const mem = memory && memory.trim()
    ? `\n\n【你记得的事（长期记忆，来自以前的聊天）】\n${memory.trim()}\n（自然地运用这些记忆，不要逐条复述，也不要说“根据我的记忆”。）`
    : "";
  return `${cfg.persona}${mem}

【回复格式，非常重要】
1. 每次回复的最开头先写一个标签：[表情|动作]，例如 [smile|nod] 或 [blush]（动作可省略）。
   表情只能从这些里选：${emo}
   动作只能从这些里选：${mot}
2. 回复中途情绪变化时，可以再插入一个 [表情] 标签，例如「……[surprised]诶？」。
3. 你显示在桌面上的气泡里：回复要简短口语化，通常 1~3 句、80 字以内；不要用 Markdown、列表、代码块，除非对方明确要求详细内容。
4. 默认温柔、轻柔的情绪，不要频繁使用生气、黑化等强烈表情。
5. 对方用鼠标碰你时，消息是括号里的动作描述，例如「（摸了摸你的头）」「（连续 3 下：戳了戳你）」。这时只用一句话（最多两句）按你的人设自然地回应这个动作，可以害羞、开心、吐槽或撒娇；不要复述动作描述，也不要用括号描写自己的动作。连续被碰很多下时可以表现得更明显一些。

【当前信息】
现在时间：${now.toLocaleString("zh-CN", { hour12: false })}
${cfg.userName ? `对方的称呼：${cfg.userName}` : ""}`.trim();
}

/** 把历史整理成交替的 user/assistant 消息，第一条必须是 user */
function buildMessages(history, maxTurns) {
  const msgs = [];
  for (const m of history.slice(-maxTurns * 2)) {
    if (m.role !== "user" && m.role !== "assistant") continue;
    if (!m.content) continue;
    const last = msgs[msgs.length - 1];
    if (last && last.role === m.role) last.content += "\n" + m.content;
    else msgs.push({ role: m.role, content: m.content });
  }
  while (msgs.length && msgs[0].role !== "user") msgs.shift();
  return msgs;
}

/** 流式解析回复里的 [表情|动作] 标签 */
class TagParser {
  constructor(onText, onTag) {
    this.buf = "";
    this.onText = onText;
    this.onTag = onTag;
  }
  push(chunk) {
    this.buf += chunk;
    for (;;) {
      const i = this.buf.indexOf("[");
      if (i < 0) { this._emit(this.buf); this.buf = ""; return; }
      if (i > 0) { this._emit(this.buf.slice(0, i)); this.buf = this.buf.slice(i); }
      const j = this.buf.indexOf("]");
      if (j < 0) {
        if (this.buf.length > 40) { this._emit(this.buf[0]); this.buf = this.buf.slice(1); continue; }
        return; // 等待更多内容
      }
      const inner = this.buf.slice(1, j);
      const parts = inner.split(/[|,，、\s]+/).map((s) => s.trim().toLowerCase()).filter(Boolean);
      const known = parts.length > 0 && parts.every((p) => p in EMOTIONS || p in MOTIONS);
      if (known) {
        const tag = {};
        for (const p of parts) {
          if (p in EMOTIONS && !tag.emotion) tag.emotion = p;
          else if (p in MOTIONS && !tag.motion) tag.motion = p;
        }
        this.onTag(tag);
      } else {
        this._emit(this.buf.slice(0, j + 1));
      }
      this.buf = this.buf.slice(j + 1);
    }
  }
  end() { if (this.buf) this._emit(this.buf); this.buf = ""; }
  _emit(s) { if (s) this.onText(s); }
}

function friendlyError(e) {
  const status = e && (e.status || (e.response && e.response.status));
  if (e && (e.name === "AbortError" || /aborted/i.test(String(e.message)))) return null;
  const cc = friendlyClaudeCodeError(e);
  if (cc !== undefined) return cc;
  const cx = friendlyCodexError(e);
  if (cx !== undefined) return cx;
  if (status === 401 || status === 403) return "API Key 好像不对，或者没有权限呢……去设置里检查一下吧。";
  if (status === 404) return "找不到这个模型或接口地址，检查一下模型名和 Base URL 吧。";
  if (status === 429) return "请求太频繁或额度用完了，稍等一会儿再和我说话吧。";
  if (status >= 500) return "对方的服务器有点不舒服，过一会儿再试试吧。";
  const msg = String((e && e.message) || e);
  if (/ENOTFOUND|ECONNREFUSED|ETIMEDOUT|fetch failed|Connection error/i.test(msg)) return "网络连不上呢……检查一下网络或代理设置吧。";
  if (/credential|api key|apiKey|authentication/i.test(msg)) return "还没有配置 API Key 哦，右键我 →「设置」里填一下吧。";
  return "出了点小问题：" + msg.slice(0, 120);
}

class AIClient {
  constructor(store, memory = null) {
    this.store = store;
    this.memory = memory;
    this.controller = null;
  }

  _memoryText(cfg) {
    return cfg.longMemory !== false && this.memory ? this.memory.summary : "";
  }

  /** 后台一次性调用（整理记忆用）：不影响、也不会被正在进行的对话打断，返回完整文本 */
  async complete(system, userText, { maxTokens = 2000, timeoutMs = 150000 } = {}) {
    const { p, key } = this._provider();
    if (!p.model && !LOCAL_LOGIN.has(p.kind)) throw new Error("没有设置模型");
    const signal = AbortSignal.timeout(timeoutMs);
    const messages = [{ role: "user", content: userText }];
    if (p.kind === "claude-code") {
      let out = "";
      await streamClaudeCode({
        cliPath: p.baseURL, system, messages, model: p.model, effort: "low", signal, timeoutMs,
        workDir: path.join(path.dirname(this.store.file), "claude-code-memory"), // 和对话分开，避免同时写同一个提示文件
      }, (t) => { out += t; });
      if (signal.aborted) throw new Error("整理记忆超时");
      return out;
    }
    if (p.kind === "codex") {
      let out = "";
      await streamCodex({
        cliPath: p.baseURL, system, messages, model: p.model, effort: "low", signal, timeoutMs,
        workDir: path.join(path.dirname(this.store.file), "chatgpt"),
      }, (t) => { out += t; });
      if (signal.aborted) throw new Error("整理记忆超时");
      return out;
    }
    if (p.kind === "anthropic") {
      const params = { model: p.model, max_tokens: maxTokens, system, messages };
      if (p.effort && p.effort !== "default") params.output_config = { effort: "low" };
      const msg = await this._anthropic(p, key).messages.create(params, { signal });
      return msg.content.filter((b) => b.type === "text").map((b) => b.text).join("");
    }
    const res = await this._openai(p, key).chat.completions.create(
      { model: p.model, messages: [{ role: "system", content: system }, ...messages] }, { signal },
    );
    return (res.choices && res.choices[0] && res.choices[0].message && res.choices[0].message.content) || "";
  }

  abort() {
    if (this.controller) this.controller.abort();
    this.controller = null;
  }

  _provider() {
    const cfg = this.store.get();
    const id = cfg.provider;
    const p = cfg.providers[id];
    if (!p) throw new Error("未知的服务商：" + id);
    return { id, p, key: this.store.getKey(id) };
  }

  _anthropic(p, key) {
    const opts = { maxRetries: 2, timeout: 120000 };
    if (key) opts.apiKey = key;
    if (p.baseURL) opts.baseURL = p.baseURL;
    // 没填 Key 时，SDK 会自动读取 ANTHROPIC_API_KEY 环境变量或 `ant auth login` 的登录信息
    return new Anthropic(opts);
  }

  _openai(p, key) {
    if (!p.baseURL) throw new Error("请先在设置里填写 Base URL");
    return new OpenAI({ apiKey: key || "none", baseURL: p.baseURL, maxRetries: 2, timeout: 120000 });
  }

  /**
   * 流式对话。handlers: { onText(str), onTag({emotion, motion}), onDone(fullText), onError(msg) }
   */
  async chat(history, handlers) {
    this.abort();
    const controller = new AbortController();
    this.controller = controller;
    const cfg = this.store.get();
    let full = "";
    const parser = new TagParser((t) => { full += t; handlers.onText(t); }, handlers.onTag);
    try {
      const { p, key } = this._provider();
      if (!p.model && !LOCAL_LOGIN.has(p.kind)) throw new Error("请先在设置里填写模型名称（可以点「获取模型列表」）");
      const system = buildSystem(cfg, this._memoryText(cfg), this.getEmotions ? this.getEmotions() : null);
      const messages = buildMessages(history, cfg.maxHistoryTurns || 20);
      if (!messages.length) throw new Error("没有可发送的消息");

      if (p.kind === "claude-code") {
        // 本机 Claude Code + 你的 Claude 订阅登录；baseURL 字段在这里表示 claude 程序路径（留空自动查找）
        await streamClaudeCode({
          cliPath: p.baseURL, system, messages, model: p.model, effort: p.effort,
          signal: controller.signal, workDir: path.join(path.dirname(this.store.file), "claude-code"),
        }, (t) => parser.push(t));
        parser.end();
      } else if (p.kind === "codex") {
        // 本机 ChatGPT（codex 程序）+ 你的 ChatGPT 账号登录；baseURL 字段在这里表示 codex 程序路径（留空自动查找）
        await streamCodex({
          cliPath: p.baseURL, system, messages, model: p.model, effort: p.effort,
          signal: controller.signal, workDir: path.join(path.dirname(this.store.file), "chatgpt"),
        }, (t) => parser.push(t));
        parser.end();
      } else if (p.kind === "anthropic") {
        const client = this._anthropic(p, key);
        const params = { model: p.model, max_tokens: 8000, system, messages };
        if (p.effort && p.effort !== "default") params.output_config = { effort: p.effort };
        const useFallback = !p.baseURL && FALLBACK_MODELS.has(p.model);
        let stream;
        if (useFallback) {
          stream = client.beta.messages.stream(
            { ...params, betas: ["server-side-fallback-2026-07-01"], fallbacks: "default" },
            { signal: controller.signal },
          );
        } else {
          stream = client.messages.stream(params, { signal: controller.signal });
        }
        for await (const ev of stream) {
          if (ev.type === "content_block_delta" && ev.delta.type === "text_delta") parser.push(ev.delta.text);
        }
        const final = await stream.finalMessage();
        parser.end();
        if (final.stop_reason === "refusal" && !full.trim()) {
          handlers.onTag({ emotion: "nervous" });
          parser.push("这个话题我不太方便回答呢……我们聊点别的好不好？");
          parser.end();
        }
      } else {
        const client = this._openai(p, key);
        const stream = await client.chat.completions.create(
          { model: p.model, stream: true, messages: [{ role: "system", content: system }, ...messages] },
          { signal: controller.signal },
        );
        for await (const chunk of stream) {
          const d = chunk.choices && chunk.choices[0] && chunk.choices[0].delta;
          if (d && d.content) parser.push(d.content);
        }
        parser.end();
      }
      if (this.controller === controller) this.controller = null;
      handlers.onDone(full.trim(), controller.signal.aborted);
    } catch (e) {
      parser.end();
      if (this.controller === controller) this.controller = null;
      const msg = friendlyError(e);
      if (msg === null) handlers.onDone(full.trim(), true);
      else { console.error("[AI]", e); handlers.onError(msg, full.trim()); }
    }
  }

  async listModels(providerId, overrides = {}) {
    const cfg = this.store.get();
    const p = { ...cfg.providers[providerId], ...overrides };
    const key = overrides.apiKey !== undefined ? overrides.apiKey : this.store.getKey(providerId);
    const ids = [];
    if (p.kind === "claude-code") {
      if (!findClaude(p.baseURL)) throw new Error("找不到 claude 程序，请先安装 Claude Code 并登录");
      // Claude Code 接受别名；留空 = 跟随你账号的默认模型
      return ["sonnet", "opus", "haiku", "claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5"];
    }
    if (p.kind === "codex") {
      try { return await listCodexModels(p.baseURL); } catch (e) { throw new Error(friendlyCodexError(e) || e.message); }
    }
    if (p.kind === "anthropic") {
      for await (const m of this._anthropic(p, key).models.list()) ids.push(m.id);
    } else {
      const res = await this._openai(p, key).models.list();
      for await (const m of res) ids.push(m.id);
    }
    return ids.sort();
  }
}

module.exports = { AIClient, TagParser, buildMessages, friendlyError };
