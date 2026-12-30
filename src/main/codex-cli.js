// 用本机的 ChatGPT（官方 Codex 程序：codex app-server）对话：走你自己的 ChatGPT 账号登录，不需要 API Key。
// 每次对话启动一次 codex 进程，关掉所有工具、插件和 MCP，只当成纯聊天模型用；聊天不会存进你的 ChatGPT / Codex 记录。
const { spawn, execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { buildPrompt, killTree } = require("./claude-cli");

const IS_WIN = process.platform === "win32";

// 聊天用不到的功能全部关掉：不读写文件、不跑命令、不开浏览器、不加载插件。
// 不同版本的功能名会变，所以只传当前版本认识的（见 knownFeatures）
const OFF = ["shell_tool", "unified_exec", "apps", "browser_use", "browser_use_external", "browser_use_full_cdp_access",
  "computer_use", "image_generation", "in_app_browser", "hooks", "goals", "plugins", "remote_plugin", "memories",
  "multi_agent", "tool_suggest", "view_image", "sleep_tool", "daemon_auto_start", "daemon_updates"];

/** ChatGPT / Codex 桌面版自带的 codex（目录名会随更新变化，取最新的） */
function desktopBundled() {
  if (!IS_WIN || !process.env.LOCALAPPDATA) return [];
  const ls = (d) => { try { return fs.readdirSync(d); } catch { return []; } };
  const pkgs = path.join(process.env.LOCALAPPDATA, "Packages"); // 从微软商店装的，数据可能在它自己的目录里
  const roots = [process.env.LOCALAPPDATA, ...ls(pkgs).filter((n) => /^OpenAI\./i.test(n)).map((n) => path.join(pkgs, n, "LocalCache", "Local"))];
  const found = [];
  for (const r of roots) {
    const base = path.join(r, "OpenAI", "Codex", "bin");
    for (const d of ["", ...ls(base)]) {
      const exe = path.join(base, d, "codex.exe");
      try { found.push({ exe, t: fs.statSync(exe).mtimeMs }); } catch { /* 这个目录里没有 */ }
    }
  }
  return found.sort((a, b) => b.t - a.t).map((f) => f.exe);
}

/** 查找 codex：设置里填的路径 → PATH → 官方安装位置 → ChatGPT 桌面版自带 */
function findCodex(custom) {
  const cands = [];
  if (custom) cands.push(custom);
  try {
    const out = execFileSync(IS_WIN ? "where.exe" : "which", ["codex"], { encoding: "utf8", windowsHide: true, timeout: 4000, stdio: ["ignore", "pipe", "ignore"] });
    cands.push(...out.split(/\r?\n/).map((s) => s.trim()).filter(Boolean));
  } catch { /* 不在 PATH 里 */ }
  cands.push(path.join(os.homedir(), ".local", "bin", IS_WIN ? "codex.exe" : "codex"));
  if (process.platform === "darwin") cands.push("/Applications/ChatGPT.app/Contents/Resources/codex", "/Applications/Codex.app/Contents/Resources/codex");
  cands.push(...desktopBundled());
  for (const c of cands) {
    if (IS_WIN && !/\.(exe|cmd|bat)$/i.test(c)) continue; // where 可能列出无扩展名的 sh 脚本
    try { if (fs.statSync(c).isFile()) return c; } catch { /* 下一个 */ }
  }
  return null;
}

function codexError(message, extra = {}) {
  return Object.assign(new Error(message), { codex: true }, extra);
}

function run(exe, args, opts) {
  if (IS_WIN && /\.(cmd|bat)$/i.test(exe)) {
    const q = (s) => `"${String(s).replace(/"/g, '""')}"`;
    return spawn(`${q(exe)} ${args.map(q).join(" ")}`, { ...opts, shell: true });
  }
  return spawn(exe, args, opts);
}

const featureCache = new Map();
/** 这个版本的 codex 认识哪些功能名（传了不认识的会启动失败）；按程序路径和修改时间缓存 */
function knownFeatures(exe) {
  let key = exe;
  try { key += "|" + fs.statSync(exe).mtimeMs; } catch { /* 用路径就行 */ }
  if (!featureCache.has(key)) {
    featureCache.set(key, new Promise((resolve) => {
      let out = "";
      const child = run(exe, ["features", "list"], { windowsHide: true, stdio: ["ignore", "pipe", "ignore"] });
      const timer = setTimeout(() => killTree(child), 8000);
      child.stdout.setEncoding("utf8");
      child.stdout.on("data", (d) => { out += d; });
      const end = () => { clearTimeout(timer); resolve(new Set(out.split(/\r?\n/).map((l) => l.trim().split(/\s+/)[0]).filter(Boolean))); };
      child.on("error", end);
      child.on("close", end);
    }));
  }
  return featureCache.get(key);
}

/** 开一个 codex app-server（JSON-RPC，一行一条），握手完成后交给 body 用，结束时一定关掉进程 */
async function withServer(opts, body) {
  const exe = findCodex(opts.cliPath);
  if (!exe) throw codexError("找不到 codex 程序", { code: "CODEX_NOT_FOUND" });
  const known = await knownFeatures(exe);
  if (opts.signal && opts.signal.aborted) return { aborted: true };
  const workDir = opts.workDir || path.join(os.tmpdir(), "chatgpt-pet");
  fs.mkdirSync(workDir, { recursive: true });
  const args = ["app-server"];
  for (const f of OFF) if (known.has(f)) args.push("--disable", f);
  // 不用你在 Codex 里配置的中转和通知程序，直接走 ChatGPT 账号；自带的说明文字也不要，只留人设
  for (const c of ["model_provider=openai", "notify=[]", "web_search=disabled", "project_doc_max_bytes=0", "include_permissions_instructions=false",
    "include_environment_context=false", "skills.include_instructions=false"]) args.push("-c", c);

  const child = run(exe, args, { cwd: workDir, env: { ...process.env }, windowsHide: true });
  let nextId = 0, buf = "", stderr = "", aborted = false, fail = null;
  const waiting = new Map();
  const listeners = new Set();
  const dead = new Promise((_, reject) => { fail = reject; });
  dead.catch(() => { /* 只在 race 里用 */ });
  const send = (m) => child.stdin.write(JSON.stringify(m) + "\n");
  const onLine = (line) => {
    let m;
    try { m = JSON.parse(line); } catch { return; }
    if (m.method && m.id !== undefined) { // 它反过来要批准或要数据：聊天用不到，一律拒绝
      send({ id: m.id, error: { code: -32601, message: "not supported" } });
    } else if (m.id !== undefined && waiting.has(m.id)) {
      const w = waiting.get(m.id);
      waiting.delete(m.id);
      if (m.error) w.reject(codexError(m.error.message || "未知错误")); else w.resolve(m.result);
    } else if (m.method) {
      for (const f of listeners) f(m.method, m.params || {});
    }
  };
  child.stdout.setEncoding("utf8");
  child.stdout.on("data", (d) => {
    buf += d;
    let i;
    while ((i = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, i).trim();
      buf = buf.slice(i + 1);
      if (line) onLine(line);
    }
  });
  child.stderr.setEncoding("utf8");
  child.stderr.on("data", (d) => { if (stderr.length < 4000) stderr += d; });
  child.stdin.on("error", () => { /* 进程提前退出时忽略 */ });
  child.on("error", (e) => fail(codexError("启动 codex 失败：" + e.message)));
  child.on("close", (code) => fail(codexError((stderr.trim() || `codex 意外退出（代码 ${code}）`).slice(-300))));
  const onAbort = () => { aborted = true; fail(codexError("aborted")); };
  if (opts.signal) opts.signal.addEventListener("abort", onAbort, { once: true });
  const timer = setTimeout(() => fail(codexError("ChatGPT 响应超时")), opts.timeoutMs || 180000);

  const rpc = {
    call: (method, params) => {
      const id = ++nextId;
      const p = new Promise((resolve, reject) => waiting.set(id, { resolve, reject }));
      p.catch(() => { /* 进程先退出时由 dead 报错 */ });
      send({ id, method, params });
      return Promise.race([p, dead]);
    },
    on: (f) => listeners.add(f),
    dead,
  };
  try {
    await rpc.call("initialize", { clientInfo: { name: "ai-shoujo", title: "AI Shoujo", version: "1" }, capabilities: { experimentalApi: true } });
    send({ method: "initialized" });
    return await body(rpc, workDir);
  } catch (e) {
    if (aborted) return { aborted: true };
    throw e;
  } finally {
    clearTimeout(timer);
    if (opts.signal) opts.signal.removeEventListener("abort", onAbort);
    child.stdin.end();
    killTree(child);
  }
}

/**
 * 你在 Codex 里配置的 MCP 服务器一个都不能带进聊天（可能是交易、邮件之类的真工具）。
 * 配置只会合并，写空表清不掉，所以读出名字逐个关掉。
 */
async function noMcp(rpc) {
  const r = await rpc.call("config/read", { includeLayers: false });
  const names = Object.keys((r && r.config && r.config.mcp_servers) || {});
  return Object.fromEntries(names.map((n) => [`mcp_servers.${n}.enabled`, false]));
}

/**
 * 流式对话。opts: { cliPath, system, messages, model, effort, signal, workDir, timeoutMs }
 * 返回 Promise<{ aborted }>；文字通过 onText 逐段回调。
 */
function streamCodex(opts, onText) {
  return withServer(opts, async (rpc, workDir) => {
    const { account } = await rpc.call("account/read", {});
    if (!account) throw codexError("not logged in"); // 没登录时它只会一直等，提前说清楚
    const config = await noMcp(rpc);
    // 双保险：万一还是有外部工具启动，马上停止，不把话发出去
    const unsafe = new Promise((_, reject) => rpc.on((method, p) => {
      const tool = (method === "mcpServer/startupStatus/updated" && /starting|ready/.test(p.status) && p.name)
        || (method === "item/started" && p.item && /tool|command|fileChange|webSearch/i.test(p.item.type) && p.item.type);
      if (tool) reject(codexError(`ChatGPT 带上了外部工具（${tool}），已停止`, { code: "CODEX_TOOL" }));
    }));
    unsafe.catch(() => { /* 由下面的 race 处理 */ });
    const { thread } = await rpc.call("thread/start", {
      ephemeral: true, config, cwd: workDir, approvalPolicy: "never", sandbox: "read-only", environments: [],
      baseInstructions: opts.system, ...(opts.model ? { model: opts.model } : {}),
    });
    const got = new Map(); // 每条回复已经显示了多少字；没有逐字推送的版本，等整条完成时补上
    const done = new Promise((resolve, reject) => rpc.on((method, p) => {
      if (method === "item/agentMessage/delta" && p.delta) {
        got.set(p.itemId, (got.get(p.itemId) || 0) + p.delta.length);
        onText(p.delta);
      } else if (method === "item/completed" && p.item && p.item.type === "agentMessage") {
        if (!got.get(p.item.id) && p.item.text) { got.set(p.item.id, p.item.text.length); onText(p.item.text); }
      } else if (method === "turn/completed") {
        const err = p.turn && p.turn.error;
        if (p.turn && p.turn.status === "failed") reject(codexError((err && err.message) || "未知错误", { detail: JSON.stringify(err || "") }));
        else resolve();
      }
    }));
    done.catch(() => { /* 由下面的 race 处理 */ });
    await Promise.race([unsafe, rpc.call("turn/start", {
      threadId: thread.id,
      input: [{ type: "text", text: buildPrompt(opts.messages), text_elements: [] }],
      ...(opts.effort && opts.effort !== "default" ? { effort: opts.effort } : {}),
    })]);
    await Promise.race([done, unsafe, rpc.dead]);
    return { aborted: false };
  });
}

/** 你的 ChatGPT 账号现在能用的模型 */
async function listCodexModels(cliPath) {
  const r = await withServer({ cliPath, timeoutMs: 30000 }, (rpc) => rpc.call("model/list", {}));
  return ((r && r.data) || []).map((m) => m.model || m.id).filter(Boolean);
}

/** 把 codex 的报错翻译成她说的话；不是 codex 的错误返回 undefined */
function friendlyCodexError(e) {
  if (!e || !e.codex) return undefined;
  const msg = String(e.message || "") + " " + String(e.detail || "");
  if (e.code === "CODEX_NOT_FOUND") return "找不到本机的 ChatGPT 呢……先安装 ChatGPT 桌面版并登录一下吧（「设置」页有说明）。";
  if (e.code === "CODEX_TOOL") return "ChatGPT 想用聊天以外的工具，我先拦下来啦……更新一下 ChatGPT 桌面版再试试吧。";
  if (/usage limit|limit reached|rate limit|usageLimit|429|quota/i.test(msg)) return "这段时间的 ChatGPT 用量用完啦，等额度恢复了再来找我聊天吧。";
  if (/not logged in|log ?in|sign ?in|unauthori[sz]ed|401|refresh token|authentication/i.test(msg)) return "本机的 ChatGPT 还没登录哦……打开 ChatGPT 桌面版登录一下你的账号吧。";
  if (/model/i.test(msg) && /not found|invalid|not available|not supported|unknown|does not exist/i.test(msg)) return "这个模型用不了呢，在设置里把模型留空，或者点「获取模型列表」换一个吧。";
  if (/超时/.test(msg)) return "ChatGPT 想了好久都没回我……过一会儿再试试吧。";
  if (/ENOTFOUND|ECONNREFUSED|ETIMEDOUT|network|connection|stream disconnected/i.test(msg)) return "网络连不上呢……检查一下网络或代理设置吧。";
  return "ChatGPT 出了点小问题：" + String(e.message).slice(0, 120);
}

module.exports = { findCodex, streamCodex, listCodexModels, friendlyCodexError };
