// Claude大小姐桌宠 - 主进程
const path = require("path");
const fs = require("fs");
const {
  app, BrowserWindow, ipcMain, Menu, Tray, nativeImage, screen, globalShortcut, shell, dialog,
} = require("electron");
const { Store } = require("./store");
const { AIClient, friendlyError } = require("./ai");
const { LongMemory } = require("./memory");
const { findClaude, sanitizeEnv } = require("./claude-cli");
const { findCodex } = require("./codex-cli");
const { EMOTIONS, MOTIONS } = require("../shared/vocab");

sanitizeEnv(process.env); // 从 Claude Code 会话里启动（调试）时，去掉会话专用环境变量

const ROOT = path.join(__dirname, "..", "..");
const ASSETS = path.join(ROOT, "assets");
const BUBBLE_H = 170; // 角色上方留给对话气泡的高度
const INPUT_H = 48;   // 角色脚下留给常驻输入框的高度（与 pet.css 的 --input-h 一致）
const BASE_WIDTH = { full: 400, stand: 300, bust: 330 };

// ---------- 日志与兜底 ----------
let logFile = null;
function log(...args) {
  const line = `[${new Date().toISOString()}] ${args.map((a) => (a instanceof Error ? a.stack : typeof a === "string" ? a : JSON.stringify(a))).join(" ")}\n`;
  try {
    if (!logFile) {
      const dir = path.join(app.getPath("userData"), "logs");
      fs.mkdirSync(dir, { recursive: true });
      logFile = path.join(dir, "main.log");
      if (fs.existsSync(logFile) && fs.statSync(logFile).size > 2 * 1024 * 1024) fs.renameSync(logFile, logFile + ".old");
    }
    fs.appendFileSync(logFile, line);
  } catch { /* ignore */ }
}
process.on("uncaughtException", (e) => log("uncaughtException", e));
process.on("unhandledRejection", (e) => log("unhandledRejection", e));

// 开发测试用：独立的数据目录，不影响真实配置
if (process.env.PET_USER_DATA) app.setPath("userData", process.env.PET_USER_DATA);

// ---------- 单实例 ----------
// Linux：有的桌面要这个开关才给透明窗口用带 alpha 的视觉
if (process.platform === "linux") app.commandLine.appendSwitch("enable-transparent-visuals");

if (!app.requestSingleInstanceLock()) {
  app.quit();
  process.exit(0);
}

let store, ai, memory, manifest;
let pet = null, panel = null, tray = null;
let cursorTimer = null;
let quitting = false;

function loadManifest() {
  const file = path.join(ASSETS, "manifest.json");
  if (!fs.existsSync(file)) {
    dialog.showErrorBox("缺少素材", "找不到 assets/manifest.json，程序文件可能不完整。\n" +
      (app.isPackaged ? "请重新下载安装：https://github.com/XYTong/AI_shoujo/releases" : "请在项目根目录运行：python scripts/build_assets.py"));
    app.exit(1);
  }
  return JSON.parse(fs.readFileSync(file, "utf-8"));
}

// ---------- 窗口尺寸与位置 ----------
function petSize(skinKey = store.get("skin"), scale = store.get("scale")) {
  const skin = manifest.skins[skinKey] || manifest.skins.full;
  const w = Math.round((skin.baseWidth || BASE_WIDTH[skinKey] || 300) * scale);
  // 全身形象开启腿长时，画布要相应加高（与 rig.js 的 LEG_REF 一致）
  const hasLegs = skin.legs && Object.keys(skin.legs).length > 0;
  const legFactor = hasLegs ? 1 + 0.23 * (Math.max(1, store.get("legStretch") || 1) - 1) : 1;
  // 常驻输入框时，在脚下留出一条放输入框
  const h = Math.round(w * skin.size[1] / skin.size[0] * legFactor) + BUBBLE_H + (store.get("showInput") ? INPUT_H : 0);
  return { width: w, height: h };
}

function clampToDisplay(b) {
  const d = screen.getDisplayMatching(b);
  const wa = d.workArea;
  // 至少保留 60% 宽度和角色下半身在可见区域内
  const minVisibleX = Math.round(b.width * 0.4);
  const x = Math.min(Math.max(b.x, wa.x - minVisibleX), wa.x + wa.width - b.width + minVisibleX);
  const y = Math.min(Math.max(b.y, wa.y - BUBBLE_H), wa.y + wa.height - b.height);
  return { ...b, x: Math.round(x), y: Math.round(y) };
}

function initialBounds() {
  const size = petSize();
  const pos = store.get("position");
  if (pos && typeof pos.x === "number") {
    return clampToDisplay({ x: pos.x, y: pos.y, ...size });
  }
  const wa = screen.getPrimaryDisplay().workArea;
  return { x: wa.x + wa.width - size.width - 40, y: wa.y + wa.height - size.height, ...size };
}

function resizePet() {
  if (!pet) return;
  const old = pet.getBounds();
  const size = petSize();
  // 以脚底中心为锚点缩放
  const nb = clampToDisplay({
    x: Math.round(old.x + old.width / 2 - size.width / 2),
    y: old.y + old.height - size.height,
    ...size,
  });
  pet.setBounds(nb);
  savePosition();
}

function savePosition() {
  if (!pet) return;
  const b = pet.getBounds();
  store.set({ position: { x: b.x, y: b.y } });
}

// ---------- 桌宠窗口 ----------
function createPet() {
  const b = initialBounds();
  pet = new BrowserWindow({
    ...b,
    transparent: true,
    frame: false,
    resizable: false,
    maximizable: false,
    fullscreenable: false,
    skipTaskbar: true,
    hasShadow: false,
    alwaysOnTop: store.get("alwaysOnTop"),
    backgroundColor: "#00000000",
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "..", "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      backgroundThrottling: false,
    },
  });
  if (store.get("alwaysOnTop")) pet.setAlwaysOnTop(true, "floating");
  pet.setIgnoreMouseEvents(true, { forward: true });
  pet.loadFile(path.join(ROOT, "src", "renderer", "pet.html"));
  pet.once("ready-to-show", () => {
    pet.showInactive();
    if (process.env.PET_SNAPSHOT_DIR) {
      require("./devshot").run(pet, sendPet, process.env.PET_SNAPSHOT_DIR, sendChat, { openPanel, getPanel: () => panel, switchCharacter });
    }
  });

  // 渲染进程崩溃或卡死时自动恢复
  pet.webContents.on("render-process-gone", (_e, details) => {
    log("pet render-process-gone", details);
    if (!quitting) setTimeout(() => pet && !pet.isDestroyed() && pet.reload(), 1000);
  });
  pet.on("unresponsive", () => {
    log("pet unresponsive");
    setTimeout(() => pet && !pet.isDestroyed() && pet.webContents.forcefullyCrashRenderer(), 5000);
  });
  pet.webContents.on("console-message", (e) => {
    if (e.level === "warning" || e.level === "error") log("[pet]", e.message);
  });
  pet.webContents.setWindowOpenHandler(({ url }) => { shell.openExternal(url); return { action: "deny" }; });
  pet.on("closed", () => { pet = null; });
  startCursorFeed();
}

function startCursorFeed() {
  clearInterval(cursorTimer);
  let last = "";
  cursorTimer = setInterval(() => {
    if (!pet || pet.isDestroyed() || !pet.isVisible()) return;
    const c = screen.getCursorScreenPoint();
    const b = pet.getBounds();
    const msg = `${c.x - b.x},${c.y - b.y}`;
    if (msg === last) return;
    last = msg;
    pet.webContents.send("pet:cursor", { x: c.x - b.x, y: c.y - b.y });
  }, 33);
}

// ---------- 控制面板（对话 / 设置 / 关于） ----------
function openPanel(tab = "chat") {
  if (panel && !panel.isDestroyed()) {
    panel.webContents.send("panel:tab", tab);
    panel.show();
    panel.focus();
    return;
  }
  panel = new BrowserWindow({
    width: 520,
    height: 680,
    minWidth: 420,
    minHeight: 480,
    title: charName(),
    icon: path.join(ASSETS, "icon.png"),
    autoHideMenuBar: true,
    backgroundColor: "#fffaf3",
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "..", "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  panel.loadFile(path.join(ROOT, "src", "renderer", "panel.html"), { query: { tab } });
  panel.once("ready-to-show", () => panel.show());
  panel.on("page-title-updated", (e) => { e.preventDefault(); panel.setTitle(charName()); });
  panel.webContents.on("render-process-gone", (_e, d) => { log("panel gone", d); });
  panel.webContents.setWindowOpenHandler(({ url }) => { shell.openExternal(url); return { action: "deny" }; });
  panel.on("closed", () => { panel = null; });
}

// ---------- 托盘与菜单 ----------
function sendPet(channel, payload) {
  if (pet && !pet.isDestroyed()) pet.webContents.send(channel, payload);
}
function broadcast(channel, payload) {
  sendPet(channel, payload);
  if (panel && !panel.isDestroyed()) panel.webContents.send(channel, payload);
}

// ---------- 角色 ----------
function characters() {
  return manifest.characters || { claude: { name: "Claude大小姐", short: "大小姐", skins: Object.keys(manifest.skins) } };
}
function charName() {
  const c = characters()[store.get("character")];
  return c ? c.name : "Claude大小姐";
}
/** 形象要属于当前角色；不属于（或不存在）时换成该角色的第一个形象 */
function ensureSkin() {
  const id = store.get("character");
  const s = manifest.skins[store.get("skin")];
  if (s && (s.character || "claude") === id) return;
  const list = (characters()[id] || {}).skins || [];
  const def = store.defaultSkin(id);
  store.set({ skin: list.includes(def) ? def : list[0] || "full" });
}
function updateTitles() {
  if (tray) tray.setToolTip(charName());
  if (panel && !panel.isDestroyed()) panel.setTitle(charName());
}

function switchCharacter(id) {
  if (!characters()[id]) return;
  if (chatBusy) ai.abort();
  clearTimeout(memTimer);
  if (!store.switchCharacter(id)) return;
  memory.load(store.memoryName(id));
  ensureSkin();
  resizePet();
  broadcast("pet:config", publicConfig());
  refreshTray();
  updateTitles();
  if (panel && !panel.isDestroyed()) panel.reload(); // 对话记录、人设、记忆都换成新角色的
  setTimeout(() => sendPet("pet:command", { type: "greet" }), 600);
  log("切换角色", id);
}

function skinMenu() {
  const id = store.get("character");
  return Object.entries(manifest.skins).filter(([, s]) => (s.character || "claude") === id).map(([k, s]) => ({
    label: s.name, type: "radio", checked: store.get("skin") === k,
    click: () => applyConfig({ skin: k }),
  }));
}

/** 当前形象的 表情 → 图片 对应表（只含真有图的表情） */
function currentSkinEmotions() {
  const s = manifest && manifest.skins[store.get("skin")];
  return (s && s.emotions) || {};
}

/** 表情菜单：同一张图的几个表情合成一项（例如「平静 / 微笑 / 温柔」），菜单里不会出现两项是同一张图 */
function emotionMenu() {
  const byImage = new Map();
  for (const [e, img] of Object.entries(currentSkinEmotions())) {
    if (!(e in EMOTIONS)) continue;
    if (!byImage.has(img)) byImage.set(img, []);
    byImage.get(img).push(e);
  }
  return [...byImage.values()].map((es) => ({
    label: es.map((e) => EMOTIONS[e]).join(" / "),
    click: () => sendPet("pet:command", { type: "emotion", id: es[0] }),
  }));
}

function buildMenu() {
  const skin = manifest.skins[store.get("skin")] || manifest.skins.full;
  const specials = skin.specials || [];
  const chunk = (arr, n) => Array.from({ length: Math.ceil(arr.length / n) }, (_, i) => arr.slice(i * n, i * n + n));
  const specialMenu = specials.length > 30
    ? chunk(specials, 25).map((group, i) => ({
      label: `第 ${i + 1} 组`,
      submenu: group.map((s) => ({ label: s.label, click: () => sendPet("pet:command", { type: "special", id: s.id }) })),
    }))
    : specials.map((s) => ({ label: s.label, click: () => sendPet("pet:command", { type: "special", id: s.id }) }));
  return Menu.buildFromTemplate([
    { label: "和她聊天", click: () => sendPet("pet:command", { type: "toggle-input" }) },
    { label: "脚下常驻输入框", type: "checkbox", checked: store.get("showInput"), click: (i) => applyConfig({ showInput: i.checked }) },
    { label: "对话记录", click: () => openPanel("chat") },
    { type: "separator" },
    { label: "表情", submenu: emotionMenu() },
    { label: "动作", submenu: Object.entries(MOTIONS).map(([k, v]) => ({ label: v, click: () => sendPet("pet:command", { type: "motion", id: k }) })) },
    ...(specials.length ? [{ label: "特别动作", submenu: specialMenu }] : []),
    {
      label: "角色", submenu: Object.entries(characters()).map(([id, c]) => ({
        label: c.name, type: "radio", checked: store.get("character") === id, click: () => switchCharacter(id),
      })),
    },
    { label: "换装", submenu: skinMenu() },
    {
      label: "大小",
      submenu: [0.6, 0.8, 1.0, 1.2, 1.5, 2.0].map((s) => ({
        label: `${Math.round(s * 100)}%`, type: "radio", checked: Math.abs(store.get("scale") - s) < 0.01,
        click: () => applyConfig({ scale: s }),
      })),
    },
    { type: "separator" },
    { label: "总在最前", type: "checkbox", checked: store.get("alwaysOnTop"), click: (i) => applyConfig({ alwaysOnTop: i.checked }) },
    { label: "眼睛跟随鼠标", type: "checkbox", checked: store.get("followMouse"), click: (i) => applyConfig({ followMouse: i.checked }) },
    { label: "偶尔自言自语", type: "checkbox", checked: store.get("idleChatter"), click: (i) => applyConfig({ idleChatter: i.checked }) },
    { label: "开机自动启动", type: "checkbox", checked: store.get("autoStart"), click: (i) => applyConfig({ autoStart: i.checked }) },
    { type: "separator" },
    { label: "设置（AI 模型 / API）", click: () => openPanel("settings") },
    { label: pet && pet.isVisible() ? "隐藏" : "显示", click: () => togglePet() },
    { label: "回到屏幕中央", click: () => resetPosition() },
    { label: "关于", click: () => openPanel("about") },
    { label: "退出", click: () => { quitting = true; app.quit(); } },
  ]);
}

function refreshTray() {
  if (tray) tray.setContextMenu(buildMenu());
}

function createTray() {
  const icon = nativeImage.createFromPath(path.join(ASSETS, "tray.png"));
  tray = new Tray(icon.isEmpty() ? nativeImage.createEmpty() : icon);
  tray.setToolTip(charName());
  tray.on("click", () => togglePet(true));
  tray.on("double-click", () => openPanel("chat"));
  refreshTray();
}

function togglePet(forceShow) {
  if (!pet) { createPet(); return; }
  if (forceShow === true || !pet.isVisible()) pet.showInactive();
  else pet.hide();
  refreshTray();
}

function resetPosition() {
  if (!pet) return;
  const wa = screen.getDisplayNearestPoint(screen.getCursorScreenPoint()).workArea;
  const b = pet.getBounds();
  pet.setBounds({ ...b, x: Math.round(wa.x + (wa.width - b.width) / 2), y: wa.y + wa.height - b.height });
  pet.showInactive();
  savePosition();
}

// ---------- 配置变更 ----------
function publicConfig() {
  const cfg = store.get();
  const keys = {};
  for (const id of Object.keys(cfg.providers)) keys[id] = store.hasKey(id);
  return { ...cfg, keys, manifest, appVersion: app.getVersion() };
}

function applyConfig(patch) {
  if (patch.persona === null) patch = { ...patch, persona: store.defaultPersona() };
  if (patch.character !== undefined) { // 切换角色走专门的流程（人设、记录、记忆一起换）
    const { character, ...rest } = patch;
    if (Object.keys(rest).length) applyConfig(rest);
    switchCharacter(character);
    return;
  }
  const before = store.get();
  store.set(patch);
  const cfg = store.get();
  if (pet) {
    if ("alwaysOnTop" in patch) pet.setAlwaysOnTop(!!cfg.alwaysOnTop, "floating");
    if (patch.skin !== undefined && patch.skin !== before.skin) resizePet();
    if (patch.scale !== undefined && patch.scale !== before.scale) resizePet();
    if (patch.legStretch !== undefined && patch.legStretch !== before.legStretch) resizePet();
    if (patch.showInput !== undefined && patch.showInput !== before.showInput) resizePet();
  }
  if ("autoStart" in patch) {
    try { app.setLoginItemSettings({ openAtLogin: !!cfg.autoStart, path: process.execPath, args: app.isPackaged ? [] : [ROOT] }); }
    catch (e) { log("setLoginItemSettings", e); }
  }
  broadcast("pet:config", publicConfig());
  refreshTray();
}

// ---------- 点她 ----------
// 渲染进程按部位判定、合并连点后发来 { region, count }；设置好 AI 时交给 AI 按人设回应，否则用本地台词
const TOUCH_TEXT = {
  head: "摸了摸你的头", hair: "拨弄了一下你的头发", face: "轻轻戳了戳你的脸颊", ears: "摸了摸你的耳朵",
  headwear: "碰了碰你头上的饰品", arm: "拉了拉你的袖子", hand: "牵了牵你的手", body: "戳了戳你",
  skirt: "不小心碰到了你的裙摆", leg: "戳了戳你的膝盖", feet: "戳了戳你的鞋尖",
  wings: "摸了摸你的翅膀", tail: "摸了摸你的尾巴", item: "碰了碰你手里拿着的东西",
};
const TOUCH_COOLDOWN = 5000; // 两次 AI 回应之间至少隔这么久，期间的点击用本地台词，免得刷用量
let lastTouchAI = 0;
const localFound = {}; // kind → { at, custom, path }

/** 当前 AI 服务看起来能用吗（不发请求，只看有没有 Key / 模型 / 本机程序） */
function aiReady() {
  const cfg = store.get();
  const p = cfg.providers[cfg.provider];
  if (!p) return false;
  const find = { "claude-code": findClaude, codex: findCodex }[p.kind];
  if (find) {
    // 查找程序要跑一次 where，缓存一分钟
    let f = localFound[p.kind];
    if (!f || f.custom !== p.baseURL || Date.now() - f.at > 60000) f = localFound[p.kind] = { at: Date.now(), custom: p.baseURL, path: find(p.baseURL) };
    return !!f.path;
  }
  if (!p.model) return false;
  if (store.hasKey(cfg.provider) || p.noKey) return true;
  if (p.kind === "anthropic") {
    return !!process.env.ANTHROPIC_API_KEY || fs.existsSync(path.join(require("os").homedir(), ".config", "anthropic"));
  }
  return false;
}

function onTouch(region, count) {
  const text = TOUCH_TEXT[region] || TOUCH_TEXT.body;
  const now = Date.now();
  const useAI = store.get("aiTouch") !== false && !chatBusy && now - lastTouchAI > TOUCH_COOLDOWN && aiReady();
  if (!useAI) { sendPet("pet:touch-local", { region }); return; }
  lastTouchAI = now;
  const n = Math.max(1, Math.min(20, Number(count) || 1));
  sendChat(n > 1 ? `（连续 ${n} 下：${text}）` : `（${text}）`, "touch");
}

// ---------- 对话 ----------
let chatBusy = false;
function sendChat(text, source = "pet") {
  text = String(text || "").trim().slice(0, 4000);
  if (!text) return;
  store.pushHistory({ role: "user", content: text });
  broadcast("history:append", { role: "user", content: text });
  chatBusy = true;
  broadcast("ai:start", { source });
  ai.chat(store.history, {
    onText: (t) => broadcast("ai:text", t),
    onTag: (tag) => broadcast("ai:tag", tag),
    onDone: (full, aborted) => {
      chatBusy = false;
      if (full) {
        store.pushHistory({ role: "assistant", content: full });
        broadcast("history:append", { role: "assistant", content: full });
      }
      broadcast("ai:done", { aborted: !!aborted });
      scheduleMemory();
    },
    onError: (msg, partial) => {
      chatBusy = false;
      if (partial) store.pushHistory({ role: "assistant", content: partial });
      broadcast("ai:error", msg);
    },
  });
}

// ---------- 长期记忆 ----------
// 每次回复结束后看一眼：滑出上下文窗口、还没整理的旧对话攒够一批，就在后台整理成备忘
let memTimer = null;
function scheduleMemory() {
  if (store.get("longMemory") === false) return;
  clearTimeout(memTimer);
  memTimer = setTimeout(() => runMemory(false), 4000);
}
async function runMemory(force) {
  const windowMsgs = (store.get("maxHistoryTurns") || 20) * 2;
  try {
    const result = await memory.consolidate(store.history, windowMsgs, (s, u) => ai.complete(s, u), { force, name: charName() });
    if (result === "updated") { log("长期记忆已更新"); broadcast("memory:updated", memory.summary); }
    return { ok: true, result, summary: memory.summary };
  } catch (e) {
    log("整理长期记忆失败", e);
    return { ok: false, error: friendlyError(e) || String((e && e.message) || e) };
  }
}

// ---------- IPC ----------
function registerIpc() {
  ipcMain.on("pet:set-ignore", (e, ignore) => {
    const w = BrowserWindow.fromWebContents(e.sender);
    if (w) w.setIgnoreMouseEvents(!!ignore, { forward: true });
  });
  ipcMain.on("pet:drag-move", (_e, { screenX, screenY, offsetX, offsetY }) => {
    if (!pet) return;
    const b = pet.getBounds();
    pet.setBounds({ ...b, x: Math.round(screenX - offsetX), y: Math.round(screenY - offsetY) });
  });
  ipcMain.on("pet:drag-end", () => {
    if (!pet) return;
    pet.setBounds(clampToDisplay(pet.getBounds()));
    savePosition();
  });
  ipcMain.on("pet:context-menu", () => {
    if (pet) buildMenu().popup({ window: pet });
  });
  ipcMain.on("pet:scale", (_e, delta) => {
    const s = Math.min(2.5, Math.max(0.4, Math.round((store.get("scale") + delta) * 10) / 10));
    applyConfig({ scale: s });
  });
  ipcMain.on("pet:focus", () => { if (pet) pet.focus(); });
  ipcMain.on("panel:open", (_e, tab) => openPanel(tab));
  ipcMain.on("chat:send", (_e, text) => sendChat(text));
  ipcMain.on("chat:abort", () => ai.abort());
  ipcMain.on("pet:touch", (_e, t) => { if (t && typeof t.region === "string") onTouch(t.region, t.count); });
  ipcMain.on("pet:say-local", (_e, entry) => {
    // 本地台词（不走 AI）也记进对话记录，方便上下文连贯
    if (entry && entry.content) {
      store.pushHistory({ role: "assistant", content: entry.content, local: true });
    }
  });
  ipcMain.handle("cfg:get", () => publicConfig());
  ipcMain.handle("cfg:set", (_e, patch) => { applyConfig(patch || {}); return publicConfig(); });
  ipcMain.handle("key:set", (_e, provider, key) => { store.setKey(provider, String(key || "").trim()); broadcast("pet:config", publicConfig()); return true; });
  ipcMain.handle("models:list", async (_e, provider, overrides) => {
    try { return { ok: true, models: await ai.listModels(provider, overrides || {}) }; }
    catch (e) { log("models:list", e); return { ok: false, error: String(e.message || e) }; }
  });
  ipcMain.handle("history:get", () => store.history.filter((m) => !m.local).slice(-200));
  // 清空对话 = 全部忘掉（连长期记忆一起）
  ipcMain.handle("history:clear", () => {
    store.clearHistory(); memory.clear([]);
    broadcast("history:cleared"); broadcast("memory:updated", "");
    return true;
  });
  ipcMain.handle("memory:get", () => ({
    summary: memory.summary, updatedAt: memory.data.updatedAt,
    pending: memory.pending(store.history, 0).length,
  }));
  ipcMain.handle("memory:set", (_e, text) => { memory.set(text); return memory.summary; });
  ipcMain.handle("memory:clear", () => { memory.clear(store.history); broadcast("memory:updated", ""); return true; });
  ipcMain.handle("memory:consolidate", () => runMemory(true));
  ipcMain.handle("chat:busy", () => chatBusy);
  ipcMain.handle("claude:detect", (_e, custom) => findClaude(String(custom || "").trim()));
  ipcMain.handle("codex:detect", (_e, custom) => findCodex(String(custom || "").trim()));
}

// ---------- 启动 ----------
app.whenReady().then(() => {
  if (process.platform === "win32") app.setAppUserModelId("com.claude-daxiaojie.pet");
  store = new Store();
  manifest = loadManifest();
  if (!characters()[store.get("character")]) store.switchCharacter("claude");
  ensureSkin();
  memory = new LongMemory(app.getPath("userData"), store.memoryName());
  ai = new AIClient(store, memory);
  ai.getEmotions = () => Object.keys(currentSkinEmotions());
  registerIpc();
  createPet();
  createTray();
  // 第一次启动：打完招呼后弹出欢迎页，引导选一种 AI（截图测试时只有 PET_SNAPSHOT_WELCOME=1 才弹）
  if (!store.get("onboarded") && (!process.env.PET_SNAPSHOT_DIR || process.env.PET_SNAPSHOT_WELCOME)) {
    setTimeout(() => { store.set({ onboarded: true }); openPanel("welcome"); }, 2500);
  }
  // 开了开机自启的话，每次启动按当前位置重新登记一次：项目文件夹搬过家后，自启项也跟着更新
  if (store.get("autoStart") && !process.env.PET_SNAPSHOT_DIR) {
    try { app.setLoginItemSettings({ openAtLogin: true, path: process.execPath, args: app.isPackaged ? [] : [ROOT] }); }
    catch (e) { log("setLoginItemSettings", e); }
  }

  const accel = "CommandOrControl+Alt+D";
  try { globalShortcut.register(accel, () => { togglePet(true); sendPet("pet:command", { type: "toggle-input" }); }); }
  catch (e) { log("globalShortcut", e); }

  // 显示器插拔 / 分辨率变化时，确保她还在屏幕里
  const recheck = () => { if (pet) { pet.setBounds(clampToDisplay(pet.getBounds())); savePosition(); } };
  screen.on("display-removed", recheck);
  screen.on("display-metrics-changed", recheck);
  log("started", app.getVersion());
});

app.on("second-instance", () => {
  togglePet(true);
  sendPet("pet:command", { type: "say", text: "我一直在这里哦～", emotion: "smile", motion: "hop" });
});

app.on("window-all-closed", (e) => {
  // 只剩托盘时也不退出
  if (!quitting) e.preventDefault?.();
});

app.on("before-quit", () => {
  quitting = true;
  clearInterval(cursorTimer);
  globalShortcut.unregisterAll();
  if (store) { savePosition(); store.saveNow(); store.saveHistoryNow(); } // 退出时立刻写盘，最后一句也不会丢
});
