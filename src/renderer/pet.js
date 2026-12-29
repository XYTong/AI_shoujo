// 桌宠主逻辑：动画循环、交互、气泡、AI 事件
(function () {
  const api = window.pet;
  const { EMOTIONS, MOTIONS } = window.PetVocab;
  const { M, zero, combine } = window.PetMotions;
  const Lines = window.PetLines;

  const canvas = document.getElementById("stage");
  const bubble = document.getElementById("bubble");
  const bubbleText = document.getElementById("bubble-text");
  const inputBar = document.getElementById("input-bar");
  const input = document.getElementById("input");
  const sendBtn = document.getElementById("send");

  // 两种画法，接口相同：flat 画图片（可拆层），live 画 Live2D 式模型。形象里写了 live 就用后者
  const flat = new window.Rig(canvas);
  const live = new window.LiveRig(document.getElementById("live"));
  let rig = flat;
  window.__petRig = rig; // 调试：devshot 截图时记录当前是不是分层在画
  let cfg = null, manifest = null, skin = null;
  let emotion = "smile";          // 当前情绪
  let restingEmotion = "smile";   // 闲置时回到的情绪
  let emotionTimer = null, specialTimer = null;
  const active = [];               // 正在播放的动作 {name, t0}
  let talking = false, busy = false;
  let hideBubbleTimer = null;
  let lastActivity = performance.now(), sleeping = false;
  let nextIdleAt = 0;

  // ---------------- 资源 ----------------
  const assetUrl = (rel) => `../../assets/${rel}`;
  const charId = () => (cfg && cfg.character) || "claude";
  const charInfo = () => ((manifest && manifest.characters) || {})[charId()] || { name: "Claude大小姐", short: "大小姐" };

  function useRig(r) {
    if (r === rig) return;
    if (r === live) { flat.cur = flat.next = null; flat.render(0); } // 清掉上一个形象的画面
    live.canvas.hidden = r !== live;
    window.__petRig = rig = r;
  }

  let skinSeq = 0;
  async function applySkin(key) {
    const seq = ++skinSeq;
    let next = manifest.skins[key] || manifest.skins.full;
    if (next.live) {
      try { await live.open(assetUrl(next.live.model)); } catch (e) {
        console.error("模型载入失败，改用图片形象", e);
        next = manifest.skins[next.live.fallback] || manifest.skins.full;
      }
      if (seq !== skinSeq) return; // 载入期间又换了形象
    }
    skin = next;
    useRig(skin.live ? live : flat);
    rig.setRig(skin.rig, skin.size[1] / skin.size[0]);
    setTimeout(warmLayerMasks, 0);
    rig.setLegStretch(cfg.legStretch, hasLegs());
    applyInputMode();
    resize();
    await setEmotion(emotion, { instant: true, keep: true });
    if (skin.live) return;
    // 预加载常用表情
    const pre = ["smile", "happy", "blush", "surprised", "thinking", "gentle", "pout", "sleepy"];
    for (const e of pre.filter(hasEmotion)) rig.load(assetUrl(skin.images[skin.emotions[e]])).catch(() => {});
  }

  /** 当前形象有没有这个表情的图（每张图只对应脸上真是这个表情的标签，没有的就不换图） */
  const hasEmotion = (e) => !!(skin && skin.emotions && skin.emotions[e]);

  // 本地台词按角色写死了表情；换了形象没有这个表情时，退到意思最接近、脸上同一类情绪的表情。
  // 只列真的「同一类」的：大笑→开心、眨眼→微笑……对不上的（思考、困倦）就保持现在的样子
  const NEAR = {
    laugh: ["happy"], happy: ["laugh", "smile"], wink: ["smile", "happy"], smug: ["smile"],
    gentle: ["smile"], smile: ["gentle"], tsundere: ["pout"], love: ["blush"], nervous: ["blush"],
    teary: ["sad"], cry: ["sad"], shocked: ["surprised"], ojou: ["smug", "laugh"],
  };
  const resolveEmotion = (e) => (hasEmotion(e) ? e : (NEAR[e] || []).find(hasEmotion) || null);

  function hasLegs() { return !!(skin && skin.legs && Object.keys(skin.legs).length); }

  /** 构建脚本给的是 [裙摆下沿, 脚踝]，这里补上腰线和袜口，得到分摊拉伸的四个节点 */
  function legKnots(name) {
    const r = skin.legs && skin.legs[name];
    if (!r) return null;
    const waist = Math.max(skin.rig.neck[1] + 0.1, r[0] - 0.27);
    return [waist, r[0], r[1] - 0.035, r[1]];
  }

  let currentImage = null;
  async function showImage(name, ms) {
    currentImage = name;
    window.__petImage = name;
    if (skin.live) { live.show(name); return; }
    const rel = skin.images[name];
    if (!rel) return;
    const ov = skin.overlays && skin.overlays[name];
    const parts = ov ? { blink: ov.blink && assetUrl(ov.blink), mouth: ov.mouth && assetUrl(ov.mouth) } : null;
    // 拆过层的姿势：头、五官、头发分层画，头和眼睛能真正转向鼠标
    const spec = skin.layered && skin.layered[name];
    const layered = spec ? { spec, resolve: assetUrl } : null;
    try { await rig.show(assetUrl(rel), ms, parts, legKnots(name), layered); } catch (e) { console.error("加载图片失败", rel, e); }
  }

  /** 设置情绪；keep=true 表示作为常驻情绪，否则一段时间后回到常驻情绪 */
  async function setEmotion(e, opts = {}) {
    if (!(e in EMOTIONS)) return;
    // 常驻（闲置）时优先用拆过层的那张：只有分层的图，头和眼睛才能跟着鼠标转。
    // 默认常驻是「微笑」，但新形象只给「平静」拆了层，这时常驻改用平静
    if (opts.keep && e === "smile" && skin && skin.layered) {
      const L = skin.layered, s0 = resolveEmotion("smile");
      if (!(s0 && L[skin.emotions[s0]]) && L[skin.emotions.neutral]) e = "neutral";
    }
    const r = resolveEmotion(e);
    if (!r) {
      // 一时的表情没有对应的图：保持现在的样子，不拿不相干的表情凑数；常驻表情没有就回到默认
      if (!opts.keep) return;
      e = "neutral";
    } else e = r;
    emotion = e;
    clearTimeout(emotionTimer);
    clearTimeout(specialTimer);
    await showImage(skin.emotions[e], opts.instant ? 0 : 300);
    if (!opts.keep) {
      emotionTimer = setTimeout(() => { if (!talking && !busy) setEmotion(restingEmotion, { keep: true }); }, opts.hold || 9000);
    }
  }

  async function playSpecial(id, hold = 5000) {
    clearTimeout(emotionTimer);
    clearTimeout(specialTimer);
    await showImage(id, 300);
    play("hop");
    specialTimer = setTimeout(() => setEmotion(restingEmotion, { keep: true }), hold);
  }

  function play(name) {
    if (!M[name]) return;
    for (let i = active.length - 1; i >= 0; i--) if (active[i].name === name) active.splice(i, 1);
    active.push({ name, t0: performance.now() / 1000 });
  }

  // ---------------- 尺寸 ----------------
  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = canvas.clientWidth, h = canvas.clientHeight;
    canvas.width = Math.max(1, Math.round(w * dpr));
    canvas.height = Math.max(1, Math.round(h * dpr));
  }
  window.addEventListener("resize", resize);

  // ---------------- 动画循环 ----------------
  const look = [0, 0];
  const eye = [0, 0];       // 眼珠（只在分层姿势里有效），比头转得快、幅度也更大
  let lookTarget = [0, 0];
  let cursor = null, cursorMovedAt = 0;
  const phys = { hair: 0, hairV: 0, skirt: 0, skirtV: 0 };
  let prevDrive = 0, dragVX = 0;
  let nextBlink = 2, blinkStart = -10, lastTextAt = 0;
  let last = performance.now() / 1000;

  function frame() {
    const now = performance.now() / 1000;
    const dt = Math.min(0.05, now - last);
    last = now;
    const I = cfg ? cfg.motionIntensity : 0.8;

    // 视线目标：鼠标位置（相对脸部），鼠标久不动就自己随意看看
    const r = skin ? skin.rig : null;
    if (cfg && cfg.followMouse && cursor && now - cursorMovedAt < 10 && r) {
      const W = canvas.clientWidth, H = canvas.clientHeight, top = canvas.offsetTop;
      const [cxf, cyf] = rig.uvToCanvas(r.face[0], r.face[1]);
      const fx = W * cxf;
      const fy = top + H * cyf;
      const dx = (cursor.x - fx) / (W * 2.2), dy = (cursor.y - fy) / (H * 1.4);
      lookTarget = [Math.max(-1, Math.min(1, dx)), Math.max(-1, Math.min(1, dy))];
    } else {
      lookTarget = [Math.sin(now * 0.23) * 0.35 + Math.sin(now * 0.61) * 0.15, Math.sin(now * 0.17) * 0.12 + 0.05];
    }
    if (sleeping) lookTarget = [0, 0.7];
    // 头部跟随带慢阻尼（Live2D 里 AngleX 一般也会做平滑）
    const ease = Math.min(1, dt * 1.6);
    look[0] += (lookTarget[0] - look[0]) * ease;
    look[1] += (lookTarget[1] - look[1]) * ease;
    // 眼睛先到、头随后跟上（真人和 Live2D 都是这样）
    const eEase = Math.min(1, dt * 9);
    for (let i = 0; i < 2; i++) {
      const t = Math.max(-1, Math.min(1, lookTarget[i] * 1.35));
      eye[i] += (t - eye[i]) * eEase;
    }

    // 叠加动作
    const d = zero();
    for (let i = active.length - 1; i >= 0; i--) {
      const a = active[i], m = M[a.name];
      let t = (now - a.t0) / m.dur;
      if (m.loop) t %= 1;
      else if (t >= 1) { active.splice(i, 1); continue; }
      combine(d, m.f(t, I));
    }
    if (talking) combine(d, M.talk.f((now % M.talk.dur) / M.talk.dur, I));

    // 呼吸 & 闲置摇摆
    const breathRate = sleeping ? 5.2 : 3.8;
    const breath = (Math.sin(now * 2 * Math.PI / breathRate) * 0.5 + 0.5) * (0.6 + 0.4 * I) + d.breath;
    const idleSway = Math.sin(now * 0.55) * 0.006 * I;

    const s = rig.state;
    s.look = [look[0] + d.lookX, look[1] + d.lookY];
    s.eye = [eye[0], eye[1]];
    // 头只轻微倾斜（约 ±1.5°），刚体转动，不做局部拉伸
    s.headRot = look[0] * -0.026 + Math.sin(now * 0.37) * 0.008 * I + d.headRot;
    s.breath = breath;
    // 身体也朝鼠标方向轻轻倾一点（约为头部的 1/4），头 / 身体 / 头发跟随幅度和延迟各不相同，才显得自然
    s.bodyRot = idleSway + d.bodyRot - look[0] * 0.007;
    s.bodyOff = [d.offX, d.offY];
    s.bodyScale = [d.sx, d.sy];
    s.wave = 0.6 + 0.5 * I;

    // 眨眼：每 2.5~6 秒一次，偶尔连眨两下；睡着时闭眼
    if (now >= nextBlink) {
      blinkStart = now;
      nextBlink = now + 2.5 + Math.random() * 3.5;
      if (Math.random() < 0.18) nextBlink = now + 0.42;
    }
    // 0.1 秒合上，停一下，0.2 秒睁开：睁比闭慢，头尾都减速
    const bt = now - blinkStart, soft = (x) => x * x * (3 - 2 * x);
    const blinkAmt = bt < 0 || bt >= 0.34 ? 0 : bt < 0.1 ? soft(bt / 0.1) : bt < 0.14 ? 1 : 1 - soft((bt - 0.14) / 0.2);
    s.blink = sleeping ? 1 : blinkAmt;
    // 口型：文字流进来的时候开合
    const speaking = talking && now - lastTextAt < 0.35;
    const mouthTarget = speaking ? Math.max(0, Math.sin(now * 17) * 0.6 + Math.sin(now * 7.3) * 0.4) : 0;
    s.mouth += (mouthTarget - s.mouth) * Math.min(1, dt * 22);

    // 头发 / 裙摆弹簧物理：身体和头的运动、拖动窗口都会带动它们
    const drive = s.bodyRot * 1.2 + s.headRot * 0.6 + s.bodyOff[0] * 6;
    const vel = (drive - prevDrive) / Math.max(dt, 1e-3);
    prevDrive = drive;
    const force = -vel * 0.9 - dragVX * 0.0009;
    phys.hairV += (-70 * phys.hair - 5.5 * phys.hairV + force * 8) * dt;
    phys.hair += phys.hairV * dt;
    phys.skirtV += (-45 * phys.skirt - 4.5 * phys.skirtV + force * 5) * dt;
    phys.skirt += phys.skirtV * dt;
    phys.hair = Math.max(-0.6, Math.min(0.6, phys.hair));
    phys.skirt = Math.max(-0.6, Math.min(0.6, phys.skirt));
    s.hairSwing = phys.hair;
    s.skirtSwing = phys.skirt;
    dragVX *= Math.pow(0.02, dt);

    rig.update(dt);
    rig.render(now);
    placeBubble(now);
    tickIdle(now);
    requestAnimationFrame(frame);
  }

  // ---------------- 气泡 ----------------
  // 气泡底边跟着头顶走（换图、腿长、缩放都会改变头顶位置），每 0.25 秒更新一次
  let lastPlace = 0, lastBottom = "";
  function placeBubble(now) {
    if (now - lastPlace < 0.25 || !rig.cur) return;
    lastPlace = now;
    const H = canvas.clientHeight, top = canvas.offsetTop;
    const [, cy] = rig.uvToCanvas(0.5, rig.topV);
    const headTop = top + H * cy;
    const bottomPx = Math.max(0, Math.round(window.innerHeight - headTop + 4));
    const val = Math.min(bottomPx, window.innerHeight - 40) + "px";
    if (val !== lastBottom) { lastBottom = val; document.body.style.setProperty("--bubble-bottom", val); }
  }


  function showBubble(html, isHtml) {
    clearTimeout(hideBubbleTimer);
    if (isHtml) bubbleText.innerHTML = html; else bubbleText.textContent = html;
    bubble.classList.remove("hidden");
    bubbleText.scrollTop = bubbleText.scrollHeight;
  }
  function hideBubbleLater(extra = 0) {
    clearTimeout(hideBubbleTimer);
    const len = bubbleText.textContent.length;
    const ms = ((cfg && cfg.bubbleSeconds) || 8) * 1000 + Math.min(20000, len * 120) + extra;
    hideBubbleTimer = setTimeout(() => bubble.classList.add("hidden"), ms);
  }

  /** 本地说话（不走 AI） */
  let typeTimer = null;
  function say([text, emo, motion], record = false) {
    if (busy) return;
    clearInterval(typeTimer);
    if (emo) setEmotion(emo);
    if (motion) play(motion);
    // 打字机效果，同时驱动口型
    let i = 0;
    showBubble("");
    talking = true;
    typeTimer = setInterval(() => {
      i += 1;
      bubbleText.textContent = text.slice(0, i);
      if (rig.speak) rig.speak(text[i - 1]);
      lastTextAt = performance.now() / 1000;
      if (i >= text.length) {
        clearInterval(typeTimer);
        if (!busy) talking = false;
        hideBubbleLater();
      }
    }, 55);
    if (record) api.send("pet:say-local", { content: text });
  }

  // ---------------- 输入框 ----------------
  // 常驻模式：输入框一直显示在脚下（窗口底部留出 --input-h）；否则双击才弹出，盖在脚上
  function applyInputMode() {
    const pinned = !!(cfg && cfg.showInput);
    document.documentElement.style.setProperty("--input-h", pinned ? "48px" : "0px");
    if (pinned) inputBar.classList.remove("hidden");
    else if (document.activeElement !== input) inputBar.classList.add("hidden");
    const who = charInfo().name;
    input.placeholder = pinned ? `和${who}说点什么…（回车发送）` : `和${who}说点什么…（Esc 关闭）`;
    document.title = charInfo().name;
  }
  function toggleInput(force) {
    const pinned = !!(cfg && cfg.showInput);
    const show = pinned ? force !== false : force !== undefined ? force : inputBar.classList.contains("hidden");
    if (!pinned) inputBar.classList.toggle("hidden", !show);
    if (show) {
      api.send("pet:focus");
      setTimeout(() => input.focus(), 30);
      api.send("pet:set-ignore", false);
    } else {
      input.blur();
    }
  }
  inputBar.addEventListener("submit", (e) => {
    e.preventDefault();
    if (busy) { api.send("chat:abort"); return; }
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    api.send("chat:send", text);
  });
  input.addEventListener("keydown", (e) => { if (e.key === "Escape") toggleInput(false); });

  // ---------------- AI 事件 ----------------
  let streamText = "";
  api.on("ai:start", () => {
    clearInterval(typeTimer);
    busy = true;
    streamText = "";
    sendBtn.textContent = "■"; sendBtn.classList.add("stop"); sendBtn.title = "停止";
    showBubble('<span class="typing"><span></span><span></span><span></span></span>', true);
    setEmotion("thinking", { keep: true });
    wakeUp();
  });
  api.on("ai:text", (t) => {
    if (!streamText) bubbleText.textContent = "";
    streamText += t;
    if (rig.speak) rig.speak(t);
    talking = true;
    lastTextAt = performance.now() / 1000;
    bubbleText.textContent = streamText.replace(/^\s+/, "");
    bubbleText.scrollTop = bubbleText.scrollHeight;
    clearTimeout(hideBubbleTimer);
    bubble.classList.remove("hidden");
  });
  api.on("ai:tag", (tag) => {
    if (tag.emotion) setEmotion(tag.emotion, { keep: true });
    if (tag.motion) play(tag.motion);
  });
  function endStream() {
    busy = false;
    talking = false;
    sendBtn.textContent = "➤"; sendBtn.classList.remove("stop"); sendBtn.title = "发送";
  }
  api.on("ai:done", ({ aborted }) => {
    endStream();
    if (!streamText.trim()) {
      if (aborted) bubble.classList.add("hidden");
      else showBubble("……（她好像什么都没说）");
    }
    hideBubbleLater(4000);
    // 一段时间后回到常驻表情
    emotionTimer = setTimeout(() => setEmotion(restingEmotion, { keep: true }), 15000);
  });
  api.on("ai:error", (msg) => {
    endStream();
    showBubble(msg);
    bubbleText.classList.add("err");
    setTimeout(() => bubbleText.classList.remove("err"), 12000);
    setEmotion("nervous", { hold: 8000 });
    play("shiver");
    hideBubbleLater(4000);
  });

  // ---------------- 菜单 / 托盘命令 ----------------
  api.on("pet:command", (c) => {
    wakeUp();
    switch (c.type) {
      case "emotion": setEmotion(c.id, { hold: 12000 }); break;
      case "motion": play(c.id); break;
      case "special": playSpecial(c.id); break;
      case "toggle-input": toggleInput(); break;
      case "say": say([c.text, c.emotion, c.motion]); break;
      case "greet": say(Lines.greet(charId())); break;
    }
  });

  api.on("pet:config", async (c) => {
    const oldSkin = cfg && cfg.skin;
    cfg = c; manifest = c.manifest;
    if (c.skin !== oldSkin) await applySkin(c.skin);
    else { rig.setLegStretch(c.legStretch, hasLegs()); applyInputMode(); resize(); }
  });

  // ---------------- 鼠标交互 ----------------
  let ignoring = true;
  function setIgnore(v) {
    if (v === ignoring) return;
    ignoring = v;
    api.send("pet:set-ignore", v);
  }
  function hitAt(x, y) {
    const rect = canvas.getBoundingClientRect();
    const lx = x - rect.left, ly = y - rect.top;
    if (lx < 0 || ly < 0 || lx > rect.width || ly > rect.height) return false;
    return rig.hit(lx, ly, rect.width, rect.height);
  }
  function overUI(x, y) {
    const el = document.elementFromPoint(x, y);
    if (!el) return false;
    if (!inputBar.classList.contains("hidden") && inputBar.contains(el)) return true;
    if (!bubble.classList.contains("hidden") && bubble.contains(el)) return true;
    return false;
  }
  function updateHover(x, y) {
    if (drag) return;
    const hit = hitAt(x, y);
    canvas.classList.toggle("hover", !!hit);
    setIgnore(!(hit || overUI(x, y)));
  }

  api.on("pet:cursor", (p) => {
    if (!cursor || Math.abs(p.x - cursor.x) + Math.abs(p.y - cursor.y) > 2) {
      cursorMovedAt = performance.now() / 1000;
      noteActivity();
    }
    cursor = p;
    // 鼠标在窗口内时才需要判定（窗口外的事件本来就到不了这里）
    if (p.x >= 0 && p.y >= 0 && p.x < window.innerWidth && p.y < window.innerHeight) updateHover(p.x, p.y);
    else setIgnore(true);
  });
  window.addEventListener("mousemove", (e) => updateHover(e.clientX, e.clientY));

  let drag = null, clickTimer = null;
  canvas.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    const hit = hitAt(e.clientX, e.clientY);
    if (!hit) return;
    canvas.setPointerCapture(e.pointerId);
    drag = { x: e.clientX, y: e.clientY, sx: e.screenX, sy: e.screenY, moved: false, hit, lastSX: e.screenX, lastT: performance.now() };
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!drag) return;
    if (!drag.moved && Math.hypot(e.screenX - drag.sx, e.screenY - drag.sy) > 4) {
      drag.moved = true;
      document.body.classList.add("dragging");
      setEmotion("surprised", { hold: 2500 });
    }
    if (drag.moved) {
      const t = performance.now();
      dragVX = dragVX * 0.5 + ((e.screenX - drag.lastSX) / Math.max(1, t - drag.lastT)) * 1000 * 0.5;
      drag.lastSX = e.screenX; drag.lastT = t;
      api.send("pet:drag-move", { screenX: e.screenX, screenY: e.screenY, offsetX: drag.x, offsetY: drag.y });
    }
  });
  canvas.addEventListener("pointerup", (e) => {
    if (!drag) return;
    const d = drag;
    drag = null;
    document.body.classList.remove("dragging");
    try { canvas.releasePointerCapture(e.pointerId); } catch { /* ignore */ }
    if (d.moved) {
      api.send("pet:drag-end");
      play("hop");
      setEmotion(restingEmotion, { keep: true });
      return;
    }
    // 单击（延迟以区分双击）
    clearTimeout(clickTimer);
    clickTimer = setTimeout(() => onClick(d.hit), 260);
  });
  canvas.addEventListener("dblclick", (e) => {
    clearTimeout(clickTimer);
    if (hitAt(e.clientX, e.clientY)) toggleInput();
  });
  window.addEventListener("contextmenu", (e) => {
    e.preventDefault();
    if (hitAt(e.clientX, e.clientY) || overUI(e.clientX, e.clientY)) api.send("pet:context-menu");
  });
  window.addEventListener("wheel", (e) => {
    if (!e.ctrlKey) return;
    e.preventDefault();
    api.send("pet:scale", e.deltaY < 0 ? 0.1 : -0.1);
  }, { passive: false });

  // ---------------- 点她：按部位判定，交给 AI 回应（没设置 AI 时用本地台词） ----------------
  // 拆过层的图：看点击处最上面是哪一层（头发、脸、手、裙子、翅膀……），最准。
  // 同一套身体的表情图（正面·表情全、纹章书的 book_*）共用一份分层；其他单图用骨架参数粗分。
  const LAYER_REGION = {
    "front hair": "hair", "back hair": "hair", headwear: "headwear", ears: "ears", earwear: "ears",
    face: "face", nose: "face", mouth: "face", eyewhite: "face", irides: "face", eyelash: "face", eyebrow: "face",
    neck: "body", topwear: "body", handwear: "hand", bottomwear: "skirt", legwear: "leg", footwear: "feet",
    wings: "wings", tail: "tail", objects: "item",
  };
  const SKIP_LAYERS = new Set(["blink", "mouth_open"]); // 眨眼 / 张嘴贴片盖在脸上，不参与判定
  const FRONT_SET = new Set(["calm", "smile", "closed_smile", "surprised", "shy", "puff", "serious", "aggrieved",
    "wink", "idea", "cry", "nervous", "confused", "dark", "angry", "shocked", "teary"]);
  const maskCache = new Map(); // 图层文件 → { w, h, a: Uint8Array }
  function layerMask(file) {
    if (maskCache.has(file)) return maskCache.get(file);
    const m = { w: 0, h: 0, a: null };
    maskCache.set(file, m);
    const img = new Image();
    img.onload = () => {
      const w = Math.max(8, Math.min(96, Math.round(img.width / 8))), h = Math.max(8, Math.round(w * img.height / img.width));
      const c = document.createElement("canvas"); c.width = w; c.height = h;
      const g = c.getContext("2d", { willReadFrequently: true });
      g.drawImage(img, 0, 0, w, h);
      const d = g.getImageData(0, 0, w, h).data, a = new Uint8Array(w * h);
      for (let i = 0; i < a.length; i++) a[i] = d[i * 4 + 3];
      Object.assign(m, { w, h, a });
    };
    img.src = assetUrl(file);
    return m;
  }
  /** 当前图对应的分层：自己有分层就用自己的，同一套身体的表情图借用同套的分层 */
  function bodyLayers() {
    const L = skin && skin.layered;
    if (!L || !currentImage) return null;
    if (L[currentImage]) return L[currentImage];
    const base = (n) => n.replace(/^book_/, "");
    const prefix = (n) => (n.startsWith("book_") ? "book_" : "");
    if (!FRONT_SET.has(base(currentImage))) return null;
    const k = Object.keys(L).find((n) => FRONT_SET.has(base(n)) && prefix(n) === prefix(currentImage));
    return k ? L[k] : null;
  }
  function layerRegion(hit) {
    const spec = bodyLayers();
    if (!spec) return null;
    for (let i = spec.layers.length - 1; i >= 0; i--) {
      const ly = spec.layers[i];
      if (SKIP_LAYERS.has(ly.name) || !LAYER_REGION[ly.name]) continue;
      const [x0, y0, x1, y1] = ly.rect;
      if (hit.u < x0 || hit.u >= x1 || hit.v < y0 || hit.v >= y1) continue;
      const m = layerMask(ly.file);
      if (!m.a) continue; // 还没加载好
      const mx = Math.min(m.w - 1, Math.floor((hit.u - x0) / (x1 - x0) * m.w));
      const my = Math.min(m.h - 1, Math.floor((hit.v - y0) / (y1 - y0) * m.h));
      if (m.a[my * m.w + mx] > 60) return LAYER_REGION[ly.name];
    }
    return null;
  }
  // 预先把当前形象的分层遮罩读好，第一次点击就能用
  function warmLayerMasks() {
    if (!skin || !skin.layered) return;
    for (const spec of Object.values(skin.layered)) for (const ly of spec.layers) if (LAYER_REGION[ly.name]) layerMask(ly.file);
  }

  /**
   * 点击位置 → 部位。先看分层；没有分层时用形象的骨架参数（脸、脖子、头部半径、裙摆起点）粗分。
   * 坐标是图片里的归一化 u / v；头部半径按高度算，所以横向距离要乘宽高比。
   */
  function touchRegion(hit) {
    const r = skin.rig, aspect = skin.size[0] / skin.size[1];
    const [fu, fv] = r.face, [nu, nv] = r.neck, R = r.headRadius;
    const dx = (hit.u - fu) * aspect, dy = hit.v - fv;
    const inHead = Math.hypot(dx, dy) < R * 1.25, aboveEyes = hit.v < fv - R * 0.35;
    const byLayer = hit.part || layerRegion(hit); // 模型在判定时已经知道点到哪个部件
    if (byLayer) {
      // 头顶的头发算摸头；衣服离身体中线远的是袖子
      if (byLayer === "hair" && inHead && aboveEyes) return "head";
      if (byLayer === "body" && Math.abs(hit.u - nu) * aspect > R * 1.3) return "arm";
      return byLayer;
    }
    if (hit.v < nv) {
      if (inHead) return aboveEyes ? "head" : Math.abs(dx) < R * 0.75 ? "face" : "hair";
      return aboveEyes ? "head" : "hair";
    }
    if (hit.v < r.skirtFrom) return Math.abs(hit.u - nu) * aspect > R * 1.3 ? "arm" : "body";
    if (hit.v > 0.9) return "feet";
    return hit.v < r.skirtFrom + 0.22 ? "skirt" : "leg";
  }
  // 点下去马上有反应（表情 + 小动作），台词等连点结束后再说
  const TOUCH_FX = {
    head: ["blush", "wiggle"], hair: ["surprised", "tilt"], face: ["surprised", "shiver"], arm: ["blush", "lean"],
    body: ["surprised", "hop"], skirt: ["blush", "shiver"], leg: ["surprised", "hop"], feet: ["surprised", "hop"],
    hand: ["blush", "lean"], ears: ["surprised", "shiver"], headwear: ["surprised", "tilt"],
    wings: ["surprised", "wiggle"], tail: ["surprised", "shiver"], item: ["smile", "tilt"],
  };
  let touch = null;
  function onClick(hit) {
    wakeUp();
    if (busy) return;
    const region = touchRegion(hit);
    const [emo, motion] = TOUCH_FX[region] || TOUCH_FX.body;
    setEmotion(emo, { hold: 2500 });
    play(motion);
    // 连点合并成一次：同一部位 0.7 秒内再点就累加次数
    if (touch && touch.region !== region) flushTouch();
    if (!touch) touch = { region, count: 0, timer: null };
    touch.count += 1;
    clearTimeout(touch.timer);
    touch.timer = setTimeout(flushTouch, 700);
  }
  function flushTouch() {
    if (!touch) return;
    const t = touch;
    touch = null;
    clearTimeout(t.timer);
    api.send("pet:touch", { region: t.region, count: t.count });
  }
  // 调试用：截图脚本用来测部位判定和模拟点击
  const probe = (u, v) => (rig.at && rig.at(u, v)) || { u, v };
  window.__petRegion = (u, v) => (rig.at && !rig.at(u, v) ? null : touchRegion(probe(u, v)));
  window.__petTouch = (u, v) => onClick(probe(u, v));
  window.__petFace = () => skin.rig.face;

  // 主进程决定不走 AI（没设置、冷却中、正在回话）时，用本地台词
  api.on("pet:touch-local", ({ region }) => {
    if (busy) return;
    say(["head", "hair", "ears", "headwear"].includes(region) ? Lines.headpat(charId()) : Lines.poke(charId()));
  });

  // ---------------- 闲置 / 睡觉 / 自言自语 ----------------
  function noteActivity() {
    lastActivity = performance.now();
    if (sleeping && cursor && cursor.x > -200 && cursor.y > -200 && cursor.x < window.innerWidth + 200 && cursor.y < window.innerHeight + 200) wakeUp(true);
  }
  function wakeUp(withLine) {
    lastActivity = performance.now();
    if (!sleeping) return;
    sleeping = false;
    restingEmotion = "smile";
    if (withLine) say(Lines.wake(charId()));
    else setEmotion("smile", { keep: true });
  }
  function scheduleIdle() {
    nextIdleAt = performance.now() + (8 + Math.random() * 14) * 60 * 1000;
  }
  let lastSmallMove = 0;
  function tickIdle() {
    const t = performance.now();
    if (busy || drag) return;
    // 每 20~40 秒做个小动作
    if (t - lastSmallMove > 20000 + Math.random() * 20000) {
      lastSmallMove = t;
      if (!sleeping && active.length === 0) play(["tilt", "sway", "nod", "lean"][Math.floor(Math.random() * 4)]);
    }
    // 10 分钟没动静就打瞌睡
    if (!sleeping && t - lastActivity > 10 * 60 * 1000) {
      sleeping = true;
      restingEmotion = "sleepy";
      setEmotion("sleepy", { keep: true });
      play("droop");
    }
    if (cfg && cfg.idleChatter && !sleeping && t > nextIdleAt && bubble.classList.contains("hidden")) {
      scheduleIdle();
      say(Lines.idle(charId()));
    }
  }

  // ---------------- 启动 ----------------
  (async function init() {
    cfg = await api.invoke("cfg:get");
    manifest = cfg.manifest;
    await applySkin(cfg.skin);
    requestAnimationFrame(frame);
    scheduleIdle();
    setTimeout(() => {
      const anyKey = Object.values(cfg.keys || {}).some(Boolean);
      const cur = (cfg.providers || {})[cfg.provider] || {};
      say(Lines.greet(charId()));
      // 本地模型 / Claude 订阅 / Anthropic（可用 ant 登录）/ 自定义接口都可能不需要 Key，只在其余服务商没配 Key 时提醒
      const mayNeedNoKey = cur.noKey || ["anthropic", "custom"].includes(cfg.provider);
      if (!anyKey && !mayNeedNoKey) setTimeout(() => say(Lines.noKey()), 9000);
    }, 800);
    console.log("render mode:", rig.mode);
  })().catch((e) => console.error("init failed", e));
})();
