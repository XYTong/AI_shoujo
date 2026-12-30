(function () {
  const api = window.pet;
  const $ = (id) => document.getElementById(id);
  let cfg = null;

  // ---------- 标签页 ----------
  function showTab(tab) {
    document.querySelectorAll("nav button").forEach((b) => b.classList.toggle("on", b.dataset.tab === tab));
    document.querySelectorAll(".tab").forEach((s) => s.classList.toggle("on", s.id === "tab-" + tab));
    if (tab === "chat") setTimeout(() => $("chat-input").focus(), 50);
    if (tab === "welcome") initWelcome();
    document.querySelector(".tab.on")?.scrollTo(0, 0);
  }
  document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => showTab(b.dataset.tab)));
  api.on("panel:tab", showTab);
  showTab(new URLSearchParams(location.search).get("tab") || "chat");

  // ---------- 对话 ----------
  const log = $("log");
  let streaming = null;
  function addMsg(role, text, cls = "") {
    const d = document.createElement("div");
    d.className = `msg ${role} ${cls}`;
    d.textContent = text;
    log.appendChild(d);
    log.scrollTop = log.scrollHeight;
    return d;
  }
  async function loadHistory() {
    log.innerHTML = "";
    const h = await api.invoke("history:get");
    for (const m of h) addMsg(m.role, m.content);
  }
  api.on("history:append", (m) => {
    if (m.role === "assistant" && streaming) { streaming.textContent = m.content; streaming = null; return; }
    addMsg(m.role, m.content);
  });
  api.on("history:cleared", () => { log.innerHTML = ""; });
  api.on("ai:start", () => { streaming = addMsg("assistant", "…"); setBusy(true); });
  api.on("ai:text", (t) => {
    if (!streaming) streaming = addMsg("assistant", "");
    if (streaming.textContent === "…") streaming.textContent = "";
    streaming.textContent += t;
    log.scrollTop = log.scrollHeight;
  });
  api.on("ai:done", () => {
    setBusy(false);
    if (streaming && (!streaming.textContent.trim() || streaming.textContent === "…")) streaming.remove();
    streaming = null;
  });
  api.on("ai:error", (msg) => {
    setBusy(false);
    if (streaming && streaming.textContent === "…") streaming.remove();
    streaming = null;
    addMsg("assistant", msg, "err");
  });
  let busy = false;
  function setBusy(b) { busy = b; $("chat-send").textContent = b ? "停止" : "发送"; }
  $("chat-form").addEventListener("submit", (e) => {
    e.preventDefault();
    if (busy) { api.send("chat:abort"); return; }
    const t = $("chat-input").value.trim();
    if (!t) return;
    $("chat-input").value = "";
    api.send("chat:send", t);
  });
  $("chat-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("chat-form").requestSubmit(); }
  });
  $("chat-clear").addEventListener("click", async () => {
    if (confirm("确定清空所有对话记录吗？她会忘记之前聊过的所有内容（长期记忆也会一起清空）。")) await api.invoke("history:clear");
  });

  // ---------- 设置 ----------
  function fillProvider() {
    const id = $("provider").value;
    const p = cfg.providers[id];
    const cc = p.kind === "claude-code", cx = p.kind === "codex", local = cc || cx;
    $("base-url").value = p.baseURL || "";
    $("base-url-label").textContent = local ? `${cc ? "claude" : "codex"} 程序路径` : "Base URL";
    $("base-url").placeholder = local ? "留空 = 自动查找"
      : p.kind === "anthropic" ? "留空 = 官方地址 https://api.anthropic.com" : "例如 https://api.example.com/v1";
    $("model").value = p.model || "";
    $("model").placeholder = cc ? "留空 = 账号默认；也可填 sonnet / opus / haiku"
      : cx ? "留空 = 跟随 ChatGPT 的默认；也可点右边选一个"
      : p.kind === "anthropic" ? "例如 claude-opus-5-5" : "点右边「获取模型列表」选一个";
    $("effort").value = p.effort || "low";
    $("effort-row").style.display = p.kind === "anthropic" || local ? "" : "none";
    $("anthropic-hint").style.display = p.kind === "anthropic" ? "" : "none";
    $("cc-hint").style.display = cc ? "" : "none";
    $("cx-hint").style.display = cx ? "" : "none";
    $("key-row").style.display = local ? "none" : "";
    if (local) detectLocal();
    $("api-key").value = "";
    $("key-state").textContent = cfg.keys[id] ? "（已保存，已加密）" : p.noKey ? "（本地模型通常不需要）" : "（未设置）";
    $("model-list").innerHTML = "";
  }

  async function detectLocal() {
    const cx = cfg.providers[$("provider").value].kind === "codex";
    const el = $(cx ? "cx-path" : "cc-path"), exe = cx ? "codex" : "claude";
    el.textContent = `（正在查找 ${exe}…）`;
    const found = await api.invoke(`${exe}:detect`, $("base-url").value.trim());
    el.textContent = found ? `（已找到：${found}）` : `（没找到 ${exe} 程序：请先安装 ${cx ? "ChatGPT 桌面版" : "Claude Code"}，或在下面填写它的路径）`;
    el.className = found ? "ok" : "bad";
  }

  function render() {
    const sel = $("provider");
    sel.innerHTML = "";
    for (const [id, p] of Object.entries(cfg.providers)) {
      const o = document.createElement("option");
      o.value = id; o.textContent = p.label + (cfg.keys[id] ? " ✓" : "");
      sel.appendChild(o);
    }
    sel.value = cfg.provider;
    fillProvider();
    $("user-name").value = cfg.userName || "";
    $("persona").value = cfg.persona || "";
    const chars = cfg.manifest.characters || { claude: { name: "Claude大小姐" } };
    const cur = cfg.character || "claude";
    const ch = $("character");
    ch.innerHTML = "";
    for (const [k, c] of Object.entries(chars)) {
      const o = document.createElement("option");
      o.value = k; o.textContent = c.name; ch.appendChild(o);
    }
    ch.value = cur;
    const name = (chars[cur] || {}).name || "她";
    $("char-hint").textContent = `当前角色：${name}。下面的 AI 模型、人设、长期记忆和形象只对${name}生效，每个角色各自保存；对话记录也是分开的。`;
    const sk = $("skin");
    sk.innerHTML = "";
    for (const [k, s] of Object.entries(cfg.manifest.skins).filter(([, s]) => (s.character || "claude") === cur)) {
      const o = document.createElement("option");
      o.value = k; o.textContent = s.name; sk.appendChild(o);
    }
    sk.value = cfg.skin;
    $("scale").value = cfg.scale; $("scale-val").textContent = Math.round(cfg.scale * 100) + "%";
    $("intensity").value = cfg.motionIntensity; $("intensity-val").textContent = cfg.motionIntensity.toFixed(1);
    $("bubble-sec").value = cfg.bubbleSeconds;
    $("leg").value = cfg.legStretch; $("leg-val").textContent = Number(cfg.legStretch).toFixed(2) + "×";
    $("follow").checked = cfg.followMouse;
    $("show-input").checked = cfg.showInput;
    $("mem-on").checked = cfg.longMemory !== false;
    $("idle").checked = cfg.idleChatter;
    $("ai-touch").checked = cfg.aiTouch !== false;
    $("top").checked = cfg.alwaysOnTop;
    $("autostart").checked = cfg.autoStart;
  }

  async function set(patch) { cfg = await api.invoke("cfg:set", patch); }

  $("provider").addEventListener("change", fillProvider);
  $("base-url").addEventListener("change", () => { if (["claude-code", "codex"].includes(cfg.providers[$("provider").value].kind)) detectLocal(); });

  async function saveAI() {
    const id = $("provider").value;
    const key = $("api-key").value.trim();
    if (key) await api.invoke("key:set", id, key);
    const patch = { provider: id, providers: { [id]: { baseURL: $("base-url").value.trim(), model: $("model").value.trim() } } };
    if (["anthropic", "claude-code", "codex"].includes(cfg.providers[id].kind)) patch.providers[id].effort = $("effort").value;
    await set(patch);
    cfg = await api.invoke("cfg:get");
    render();
    $("provider").value = id;
    fillProvider();
  }
  function status(text, ok) { const s = $("ai-status"); s.textContent = text; s.className = "hint " + (ok === true ? "ok" : ok === false ? "bad" : ""); }

  $("save-ai").addEventListener("click", async () => { await saveAI(); status("已保存", true); });
  $("test-ai").addEventListener("click", async () => {
    await saveAI();
    status("测试中…");
    const off = [];
    const cleanup = () => off.forEach((f) => f());
    off.push(api.on("ai:done", () => { status("连接成功！她已经在气泡里回复你了", true); cleanup(); }));
    off.push(api.on("ai:error", (m) => { status(m, false); cleanup(); }));
    api.send("chat:send", "（测试连接）你好呀，用一句话和我打个招呼吧。");
  });
  $("key-clear").addEventListener("click", async () => {
    const id = $("provider").value;
    await api.invoke("key:set", id, "");
    cfg = await api.invoke("cfg:get");
    fillProvider();
    status("已删除该服务商的 Key", true);
  });
  $("fetch-models").addEventListener("click", async () => {
    const id = $("provider").value;
    const btn = $("fetch-models");
    btn.disabled = true; status("正在获取模型列表…");
    const overrides = { baseURL: $("base-url").value.trim() };
    const k = $("api-key").value.trim();
    if (k) overrides.apiKey = k;
    const r = await api.invoke("models:list", id, overrides);
    btn.disabled = false;
    if (!r.ok) { status("获取失败：" + r.error, false); return; }
    const dl = $("model-list");
    dl.innerHTML = "";
    for (const m of r.models) { const o = document.createElement("option"); o.value = m; dl.appendChild(o); }
    status(`找到 ${r.models.length} 个模型，点模型输入框选择`, true);
    $("model").focus();
  });

  $("save-persona").addEventListener("click", async () => {
    await set({ persona: $("persona").value, userName: $("user-name").value.trim() });
    alert("人设已保存，下一句对话开始生效。");
  });
  $("reset-persona").addEventListener("click", async () => {
    if (!confirm("恢复默认人设？")) return;
    await set({ persona: null });
    cfg = await api.invoke("cfg:get");
    render();
  });

  // ---------- 长期记忆 ----------
  function memStatus(text, ok) { const s = $("mem-status"); s.textContent = text; s.className = "hint " + (ok === true ? "ok" : ok === false ? "bad" : ""); }
  async function loadMemory() {
    const m = await api.invoke("memory:get");
    if (document.activeElement !== $("mem-text")) $("mem-text").value = m.summary || "";
    const when = m.updatedAt ? `更新于 ${new Date(m.updatedAt).toLocaleString("zh-CN", { hour12: false })}` : "";
    $("mem-info").textContent = [when, m.pending ? `还有 ${m.pending} 句没整理` : ""].filter(Boolean).join("，");
  }
  api.on("memory:updated", () => loadMemory());
  $("mem-on").addEventListener("change", (e) => set({ longMemory: e.target.checked }));
  $("mem-save").addEventListener("click", async () => {
    $("mem-text").value = await api.invoke("memory:set", $("mem-text").value);
    memStatus("已保存", true);
    loadMemory();
  });
  $("mem-now").addEventListener("click", async () => {
    const btn = $("mem-now");
    btn.disabled = true; memStatus("正在整理…（会用一次 AI）");
    const r = await api.invoke("memory:consolidate");
    btn.disabled = false;
    if (!r.ok) memStatus("整理失败：" + r.error, false);
    else if (r.result === "updated") memStatus("整理好了", true);
    else if (r.result === "busy") memStatus("正在后台整理中，稍等一下");
    else memStatus("没有需要整理的新对话");
    loadMemory();
  });
  $("mem-clear").addEventListener("click", async () => {
    if (!confirm("清空长期记忆？对话记录会保留，但她会忘掉之前整理的备忘。")) return;
    await api.invoke("memory:clear");
    memStatus("已清空", true);
    loadMemory();
  });

  $("skin").addEventListener("change", (e) => set({ skin: e.target.value }));
  // 切换角色后主进程会重新载入这个面板（换成新角色的记录、人设和记忆）
  $("character").addEventListener("change", (e) => set({ character: e.target.value }));
  $("scale").addEventListener("input", (e) => { $("scale-val").textContent = Math.round(e.target.value * 100) + "%"; });
  $("scale").addEventListener("change", (e) => set({ scale: Number(e.target.value) }));
  $("intensity").addEventListener("input", (e) => { $("intensity-val").textContent = Number(e.target.value).toFixed(1); set({ motionIntensity: Number(e.target.value) }); });
  $("leg").addEventListener("input", (e) => { $("leg-val").textContent = Number(e.target.value).toFixed(2) + "×"; });
  $("leg").addEventListener("change", (e) => set({ legStretch: Number(e.target.value) }));
  $("bubble-sec").addEventListener("change", (e) => set({ bubbleSeconds: Math.max(3, Math.min(60, Number(e.target.value) || 8)) }));
  $("follow").addEventListener("change", (e) => set({ followMouse: e.target.checked }));
  $("show-input").addEventListener("change", (e) => set({ showInput: e.target.checked }));
  $("idle").addEventListener("change", (e) => set({ idleChatter: e.target.checked }));
  $("ai-touch").addEventListener("change", (e) => set({ aiTouch: e.target.checked }));
  $("top").addEventListener("change", (e) => set({ alwaysOnTop: e.target.checked }));
  $("autostart").addEventListener("change", (e) => set({ autoStart: e.target.checked }));

  // ---------- 欢迎页（第一次启动时弹出，引导选一种 AI） ----------
  function charLabel() {
    const chars = (cfg && cfg.manifest.characters) || {};
    return (chars[cfg && cfg.character] || {}).name || "她";
  }
  async function initWelcome() {
    if (!cfg) return; // 配置还没读到：读完后会再调一次
    $("tab-welcome").querySelector(".w-name").textContent = charLabel();
    const st = $("w-cc-status");
    st.textContent = "正在查找 Claude Code…"; st.className = "w-status hint";
    const found = await api.invoke("claude:detect", "");
    $("w-cc").classList.toggle("found", !!found);
    $("w-cc-steps").style.display = found ? "none" : "";
    st.textContent = found
      ? "✓ 已找到 Claude Code。如果还没登录过，先在终端运行一次 claude auth login --claudeai"
      : "没找到 Claude Code，按下面三步装好再来：";
    st.className = "w-status " + (found ? "ok" : "bad");
  }
  /** 跳到设置页的 AI 模型一栏，预先选好服务商（还没保存，用户填完点保存才生效） */
  function goAI(provider, hint) {
    showTab("settings");
    if (provider && cfg.providers[provider]) { $("provider").value = provider; fillProvider(); }
    status(hint || "", null);
    setTimeout(() => {
      $("provider").scrollIntoView({ block: "center" });
      const k = $("api-key");
      (k.offsetParent ? k : $("provider")).focus();
    }, 60);
  }
  document.querySelectorAll("#tab-welcome [data-pick]").forEach((b) => b.addEventListener("click", async () => {
    const pick = b.dataset.pick;
    if (pick === "later") { window.close(); return; }
    if (pick === "claudecode") {
      $("provider").value = "claudecode"; fillProvider();
      await saveAI();
      goAI("claudecode", "已切到 Claude 订阅。点「保存并测试」试一下吧");
    } else if (pick === "key") {
      // 还停在默认的 Claude 订阅上时，先帮忙选 DeepSeek；已经选过别的就保持
      goAI(cfg.provider === "claudecode" ? "deepseek" : cfg.provider, "选好服务商，填 API Key，点「获取模型列表」选一个模型，再点「保存并测试」");
    } else if (pick === "ollama") {
      goAI("ollama", "Ollama 开着的话，点「获取模型列表」选一个模型，再点「保存并测试」");
    }
  }));
  $("open-welcome").addEventListener("click", (e) => { e.preventDefault(); showTab("welcome"); });

  api.on("pet:config", (c) => { cfg = c; });

  (async () => {
    cfg = await api.invoke("cfg:get");
    render();
    $("about-version").textContent = cfg.appVersion ? "v" + cfg.appVersion : "";
    if ($("tab-welcome").classList.contains("on")) initWelcome();
    await loadHistory();
    loadMemory();
    api.invoke("chat:busy").then(setBusy);
  })();
})();
