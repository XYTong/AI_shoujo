// 用本机的 Claude Code（claude -p）对话：走你自己的 Claude 订阅登录（Pro / Max），不需要 API Key，也不用另买 API 额度。
// 每次对话启动一次 claude 进程（无工具、无 MCP、不读项目配置），只把它当成纯聊天模型用。
const { spawn, execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const IS_WIN = process.platform === "win32";

function verCmp(a, b) {
  const pa = String(a).split(/[.\-]/).map((x) => parseInt(x, 10) || 0);
  const pb = String(b).split(/[.\-]/).map((x) => parseInt(x, 10) || 0);
  for (let i = 0; i < Math.max(pa.length, pb.length); i++) {
    const d = (pa[i] || 0) - (pb[i] || 0);
    if (d) return d;
  }
  return 0;
}

/** Claude 桌面版自带的 Claude Code（版本目录会随更新变化，取最新的） */
function desktopBundled() {
  if (!IS_WIN || !process.env.LOCALAPPDATA) return [];
  const base = path.join(process.env.LOCALAPPDATA, "Claude-Data");
  const found = [];
  let dirs = [];
  try { dirs = fs.readdirSync(base); } catch { return []; }
  for (const d of dirs) {
    const cc = path.join(base, d, "claude-code");
    let vers = [];
    try { vers = fs.readdirSync(cc); } catch { continue; }
    for (const v of vers) {
      const vd = path.join(cc, v);
      if (fs.existsSync(path.join(vd, "claude.exe"))) found.push({ v, exe: path.join(vd, "claude.exe") });
      let subs = [];
      try { subs = fs.readdirSync(vd); } catch { continue; }
      for (const h of subs) {
        const exe = path.join(vd, h, "claude.exe");
        if (fs.existsSync(exe)) found.push({ v, exe });
      }
    }
  }
  return found.sort((a, b) => verCmp(b.v, a.v)).map((f) => f.exe);
}

/** 查找 claude：设置里填的路径 → PATH → 官方安装位置 → Claude 桌面版自带 */
function findClaude(custom) {
  const cands = [];
  if (custom) cands.push(custom);
  try {
    const out = execFileSync(IS_WIN ? "where.exe" : "which", ["claude"], { encoding: "utf8", windowsHide: true, timeout: 4000, stdio: ["ignore", "pipe", "ignore"] });
    cands.push(...out.split(/\r?\n/).map((s) => s.trim()).filter(Boolean));
  } catch { /* 不在 PATH 里 */ }
  cands.push(path.join(os.homedir(), ".local", "bin", IS_WIN ? "claude.exe" : "claude"));
  cands.push(...desktopBundled());
  for (const c of cands) {
    if (IS_WIN && !/\.(exe|cmd|bat)$/i.test(c)) continue; // where 可能列出无扩展名的 sh 脚本
    try { if (fs.statSync(c).isFile()) return c; } catch { /* 下一个 */ }
  }
  return null;
}

/** 从 Claude Code 会话里启动时（开发调试），去掉会话专用的环境变量，免得子进程以为自己嵌套在别的会话里 */
function sanitizeEnv(env = process.env) {
  if (!env.CLAUDECODE) return env;
  const keep = /^CLAUDE_CODE_(GIT_BASH_PATH|USE_BEDROCK|USE_VERTEX|USE_FOUNDRY)$/;
  for (const k of Object.keys(env)) {
    if (keep.test(k)) continue;
    if (k === "CLAUDECODE" || k === "CLAUDE_PID" || k === "ANTHROPIC_BASE_URL" || /^CLAUDE_CODE_/.test(k) || /^CLAUDE_AGENT_SDK_/.test(k)) delete env[k];
  }
  return env;
}

/** 历史对话拼成一段提示（claude -p 只接收一条用户消息） */
function buildPrompt(messages) {
  const last = messages[messages.length - 1];
  const prev = messages.slice(0, -1);
  if (!prev.length) return last.content;
  const lines = prev.map((m) => (m.role === "user" ? "对方：" : "你：") + m.content);
  return `（下面是你们之前的对话，供你了解上下文）\n${lines.join("\n")}\n（以上是之前的对话）\n\n对方现在说：${last.content}`;
}

function cliError(message, extra = {}) {
  return Object.assign(new Error(message), { claudeCode: true }, extra);
}

function killTree(child) {
  if (!child || child.exitCode !== null) return;
  if (IS_WIN) {
    try { execFileSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], { windowsHide: true, stdio: "ignore" }); return; } catch { /* 退回普通 kill */ }
  }
  try { child.kill(); } catch { /* ignore */ }
}

/**
 * 流式对话。opts: { cliPath, system, messages, model, effort, signal, workDir, env, timeoutMs }
 * 返回 Promise<{ aborted }>；文字通过 onText 逐段回调。
 */
function streamClaudeCode(opts, onText) {
  return new Promise((resolve, reject) => {
    const exe = findClaude(opts.cliPath);
    if (!exe) return reject(cliError("找不到 claude 程序", { code: "CLAUDE_NOT_FOUND" }));
    const workDir = opts.workDir || path.join(os.tmpdir(), "claude-pet");
    fs.mkdirSync(workDir, { recursive: true });
    const sysFile = path.join(workDir, "system-prompt.txt");
    fs.writeFileSync(sysFile, opts.system, "utf8");

    const args = [
      "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
      "--system-prompt-file", sysFile,
      "--tools", "",              // 不给任何工具：只聊天，不读写文件、不跑命令
      "--strict-mcp-config",      // 不加载 MCP 服务器
      "--setting-sources", "",    // 不读用户/项目设置（钩子等）
      "--no-session-persistence", // 不把桌宠的聊天存成 Claude Code 会话
    ];
    if (opts.model) args.push("--model", opts.model);
    if (opts.effort && opts.effort !== "default") args.push("--effort", opts.effort);

    const env = sanitizeEnv({ ...(opts.env || process.env) });
    const spawnOpts = { cwd: workDir, env, windowsHide: true };
    let child;
    try {
      if (IS_WIN && /\.(cmd|bat)$/i.test(exe)) {
        const q = (s) => `"${String(s).replace(/"/g, '""')}"`;
        child = spawn(`${q(exe)} ${args.map(q).join(" ")}`, { ...spawnOpts, shell: true });
      } else {
        child = spawn(exe, args, spawnOpts);
      }
    } catch (e) {
      return reject(cliError("启动 claude 失败：" + e.message));
    }

    let buf = "", stderr = "", streamed = false, fallbackText = "", result = null, aborted = false, settled = false;
    const finish = (fn) => { if (settled) return; settled = true; clearTimeout(timer); fn(); };
    const onAbort = () => { aborted = true; killTree(child); };
    if (opts.signal) {
      if (opts.signal.aborted) onAbort();
      else opts.signal.addEventListener("abort", onAbort, { once: true });
    }
    const timer = setTimeout(() => { killTree(child); finish(() => reject(cliError("Claude Code 响应超时"))); }, opts.timeoutMs || 180000);

    const handleLine = (line) => {
      let ev;
      try { ev = JSON.parse(line); } catch { return; }
      if (ev.type === "stream_event" && ev.event) {
        const e = ev.event;
        if (e.type === "content_block_delta" && e.delta && e.delta.type === "text_delta" && e.delta.text) {
          streamed = true;
          onText(e.delta.text);
        }
      } else if (ev.type === "assistant" && ev.message && Array.isArray(ev.message.content)) {
        for (const b of ev.message.content) if (b.type === "text" && b.text) fallbackText += b.text;
      } else if (ev.type === "result") {
        result = ev;
      }
    };

    child.stdout.setEncoding("utf8");
    child.stdout.on("data", (d) => {
      buf += d;
      let i;
      while ((i = buf.indexOf("\n")) >= 0) {
        const line = buf.slice(0, i).trim();
        buf = buf.slice(i + 1);
        if (line) handleLine(line);
      }
    });
    child.stderr.setEncoding("utf8");
    child.stderr.on("data", (d) => { if (stderr.length < 4000) stderr += d; });
    child.on("error", (e) => finish(() => reject(cliError("启动 claude 失败：" + e.message))));
    child.on("close", (code) => {
      if (buf.trim()) handleLine(buf.trim());
      if (opts.signal) opts.signal.removeEventListener("abort", onAbort);
      finish(() => {
        if (aborted) return resolve({ aborted: true });
        if (result && result.is_error) {
          const msg = typeof result.result === "string" && result.result ? result.result : (result.subtype || "未知错误");
          return reject(cliError(msg, { detail: stderr }));
        }
        if (result || streamed || fallbackText) {
          if (!streamed) {
            const t = (result && typeof result.result === "string" && result.result) || fallbackText;
            if (t) onText(t);
          }
          return resolve({ aborted: false });
        }
        reject(cliError((stderr.trim() || `claude 意外退出（代码 ${code}）`).slice(0, 300)));
      });
    });

    child.stdin.on("error", () => { /* 进程提前退出时忽略 */ });
    child.stdin.end(buildPrompt(opts.messages), "utf8");
  });
}

/** 把 Claude Code 的报错翻译成她说的话；不是 Claude Code 的错误返回 undefined */
function friendlyClaudeCodeError(e) {
  if (!e || !e.claudeCode) return undefined;
  const msg = String(e.message || "") + " " + String(e.detail || "");
  if (e.code === "CLAUDE_NOT_FOUND") return "找不到本机的 Claude Code 呢……先安装并登录一下吧（「设置」页有说明）。";
  if (/not logged in|\/login|log in|invalid api key|authentication|oauth|unauthori[sz]ed|401/i.test(msg)) {
    return "本机的 Claude Code 还没登录哦……打开终端运行 claude，输入 /login 用你的 Claude 账号登录一下吧。";
  }
  if (/usage limit|limit reached|rate limit|resets? at|429|quota/i.test(msg)) return "这段时间的 Claude 用量用完啦，等额度恢复了再来找我聊天吧。";
  if (/model/i.test(msg) && /not found|invalid|not available|unknown/i.test(msg)) return "这个模型用不了呢，在设置里把模型留空，或者换成 sonnet / haiku 试试吧。";
  if (/超时/.test(msg)) return "Claude 想了好久都没回我……过一会儿再试试吧。";
  if (/ENOTFOUND|ECONNREFUSED|ETIMEDOUT|network|connection/i.test(msg)) return "网络连不上呢……检查一下网络或代理设置吧。";
  return "Claude Code 出了点小问题：" + String(e.message).slice(0, 120);
}

module.exports = { findClaude, streamClaudeCode, friendlyClaudeCodeError, sanitizeEnv, buildPrompt, killTree };
