// Live2D 式模型的画法：用 PSD2Live 的网页播放器（MIT，见 p2l/LICENSE）显示 .p2lrt 模型。
// 对外的接口和 rig.js 的 Rig 一样，pet.js 按形象二选一，动作、点击、气泡都共用一套逻辑。
window.LiveRig = (function () {
  const Z = 1 / (1 + 2 * window.Rig.PAD); // 四周留白和 Rig 一致，转头、甩头发时不会被裁掉
  const DEG = 180 / Math.PI;
  const lim = (x, a, b) => Math.max(a, Math.min(b, x));

  // 表情 = 一组脸部参数。没写的就是平静时的值。
  // eye 睁眼程度  smile 笑眼  wink 只闭画面右边那只  browY 眉毛高低  browA 眉头（+ 委屈，- 生气）
  // form 嘴角（+ 上扬，- 下垂）  mouth / shape 不说话时张多大、什么嘴型（0~4 = 啊衣呜诶哦）
  // cheek 脸红  gloom 脸色发暗  ex / ey 眼神偏向（右、上为正）
  const REST = { eye: 1, smile: 0, wink: 0, browY: 0, browA: 0, browD: 0, form: 0, mouth: 0, cheek: 0, gloom: 0, ex: 0, ey: 0 };
  const EXPR = {
    calm: {},
    smile: { form: 0.9 },
    gentle: { form: 0.75, eye: 0.8, browY: 0.25, cheek: 0.2 },
    happy: { smile: 1, form: 1, cheek: 0.3 },
    laugh: { smile: 1, form: 1, mouth: 0.75, shape: 0, cheek: 0.3, browY: 0.4 },
    shy: { cheek: 0.9, browA: 0.7, form: 0.15, eye: 0.88, ex: 0.35, ey: -0.3 },
    love: { cheek: 0.9, form: 1, eye: 1.08, browY: 0.5 },
    pout: { browA: -0.75, browY: -0.2, form: -1, cheek: 0.4 },
    angry: { browA: -1, browY: -0.7, form: -1 },
    sad: { browA: 1, form: -0.9, eye: 0.8, ey: -0.25 },
    surprised: { eye: 1.3, browY: 0.9, mouth: 0.5, shape: 4 },
    thinking: { ex: 0.6, ey: 0.6, browY: 0.3, form: -0.3 },
    confused: { browD: 0.9, form: -0.5, ex: -0.3 },
    smug: { eye: 0.7, browA: -0.4, form: 1 },
    sleepy: { eye: 0.38, browA: 0.4 },
    wink: { wink: 1, form: 1, cheek: 0.2 },
    nervous: { browA: 0.9, cheek: 0.45, mouth: 0.55, shape: 1, ex: -0.45 },
    serious: { browA: -0.8, browY: -0.15, form: -0.15 },
    dark: { gloom: 0.4, form: 1, eye: 0.8 },
  };

  // 模型里的部件 → 点击部位；身体是一整块，再按位置细分
  const PART = [
    [/^ArtMesh(FrontHair|BackHair)/, "hair"], [/^ArtMeshEars/, "ears"], [/^ArtMeshEarwear/, "headwear"],
    [/^ArtMesh(Face|Nose|Mouth|Eye|Irides)/, "face"], [/^ArtMeshNeck/, "body"], [/^ArtMeshTail/, "tail"],
  ];
  function bodyPart(u, v) {
    const d = Math.abs(u - 0.5);
    if (d > 0.36 && v > 0.36 && v < 0.52) return "hand";
    if (v < 0.36 ? d > 0.115 : v < 0.53 && d > 0.24) return "arm";
    if (v < 0.36) return "body";
    if (v < 0.53 || (v < 0.75 && d > 0.155)) return "skirt";
    return v < 0.87 ? "leg" : "feet";
  }

  let runtime = null; // 播放器代码和 WebAssembly 只加载一次
  function loadRuntime() {
    if (!runtime) {
      runtime = (async () => {
        const [{ P2LPlayer }, wasm] = await Promise.all([import("./p2l/p2l.js"), fetch("p2l/p2l_runtime.wasm").then((r) => r.arrayBuffer())]);
        const { instance } = await WebAssembly.instantiate(wasm, {});
        return { P2LPlayer, rt: instance.exports };
      })();
      runtime.catch(() => { runtime = null; });
    }
    return runtime;
  }

  class LiveRig {
    constructor(canvas) {
      this.canvas = canvas;
      this.player = null; this.url = null; this.opening = null;
      this.rigCfg = { neck: [0.5, 0.2], face: [0.5, 0.16] };
      this.state = { headRot: 0, look: [0, 0], eye: [0, 0], breath: 0, wave: 1, hairSwing: 0, skirtSwing: 0,
        bodyRot: 0, bodyScale: [1, 1], bodyOff: [0, 0], alpha: 1, blink: 0, mouth: 0 };
      this.expr = { ...REST }; this.goal = EXPR.calm;
      this.shape = 0; this.open_ = 0;       // 现在的嘴型和张开程度
      this.queue = []; this.syl = null;     // 等着说的字、正在说的字
      canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); this.lost = true; });
      canvas.addEventListener("webglcontextrestored", () => { // 显卡重置后重新载入模型
        const url = this.url;
        this.lost = false; this._drop(false);
        if (url) this.open(url).catch((e) => console.error("模型重新载入失败", e));
      });
    }

    get mode() { return "live"; }
    get cur() { return this.player; }
    get layeredActive() { return !!this.player; }
    get topV() { return this.rigCfg.topV || 0.05; }
    setRig(cfg) { this.rigCfg = { ...this.rigCfg, ...cfg }; }
    setLegStretch() {}
    async load() {}

    _drop(gpu) {
      const p = this.player;
      this.player = null; this.url = null;
      if (!p) return;
      if (gpu) p.dispose(); else p.rt.p2l_rig_free(p.rig);
    }

    /** 载入模型；同一个模型不会重复载入 */
    async open(url) {
      if (this.url === url && this.player) return;
      if (this.opening && this.opening.url === url) return this.opening.job;
      const job = (async () => {
        const { P2LPlayer, rt } = await loadRuntime();
        const res = await fetch(url);
        if (!res.ok) throw new Error(`读不到模型 ${url}`);
        const bytes = new Uint8Array(await res.arrayBuffer());
        this._drop(true);
        const p = await P2LPlayer.fromBytes(this.canvas, rt, bytes);
        p.behaviors(0); // 眨眼、呼吸、视线都由桌宠控制
        p.view.zoom = Z;
        for (const r of p.parameterRanges()) p.setParameter(r.id, r.default);
        p.update(0);
        // 记下静止时每个点的位置：点到哪里都能换算回「图上的哪里」，转头时也不会错
        this.rest = p.meshes.map((_, m) => p.meshVertices(m).slice());
        this.part = p.meshIds.map((id) => (PART.find(([re]) => re.test(id)) || [0, null])[1]);
        this.alpha = await this._alphaMaps(p, rt);
        this.player = p; this.url = url;
      })();
      this.opening = { url, job };
      try { await job; } finally { if (this.opening && this.opening.job === job) this.opening = null; }
    }

    /** 每张贴图缩小后的透明度，点击判定用 */
    async _alphaMaps(p, rt) {
      const out = rt.p2l_alloc(16), maps = [];
      for (let i = 0; i < rt.p2l_texture_count(p.rig); i++) {
        const at = rt.p2l_texture_png(p.rig, i, out, out + 8, out + 12), n = new Uint32Array(rt.memory.buffer, out, 1)[0];
        const png = new Uint8Array(rt.memory.buffer, at, n).slice();
        const img = await createImageBitmap(new Blob([png], { type: "image/png" }));
        const k = Math.min(1, 1024 / Math.max(img.width, img.height)), w = Math.round(img.width * k), h = Math.round(img.height * k);
        const c = document.createElement("canvas"); c.width = w; c.height = h;
        const g = c.getContext("2d", { willReadFrequently: true });
        g.drawImage(img, 0, 0, w, h); img.close();
        const d = g.getImageData(0, 0, w, h).data, a = new Uint8Array(w * h);
        for (let j = 0; j < a.length; j++) a[j] = d[j * 4 + 3];
        maps.push({ w, h, a });
      }
      rt.p2l_dealloc(out, 16);
      return maps;
    }

    /** 换表情（名字见上面的 EXPR），脸部参数会平滑过渡过去 */
    async show(name) { this.goal = EXPR[name] || EXPR.calm; }

    /** 说这些字：嘴型按每个字的读音走。字来得比嘴快时跳过中间的，免得话说完了嘴还在动 */
    speak(text) {
      for (const ch of text) {
        const v = window.PetVowels.of(ch);
        if (v !== null && !(v < 0 && this.queue[this.queue.length - 1] < 0)) this.queue.push(v);
      }
      if (this.queue.length > 5) this.queue.splice(0, this.queue.length - 3);
    }

    _mouth(dt) {
      if (!this.syl && this.queue.length) {
        const v = this.queue.shift();
        this.syl = { t: 0, dur: v < 0 ? 0.14 : 0.17 + Math.random() * 0.05, shape: v < 0 ? this.shape : v, amp: v < 0 ? 0 : 0.7 + Math.random() * 0.3 };
      }
      const s = this.syl, g = this.goal, shape = s ? s.shape : g.shape === undefined ? this.shape : g.shape;
      // 换嘴型前先合上，不然会看到嘴突然跳成另一张
      if (shape !== this.shape && this.open_ > 0.03) { this.open_ = Math.max(0, this.open_ - dt * 14); return; }
      this.shape = shape;
      if (s) {
        s.t += dt;
        const want = s.amp * Math.pow(Math.sin(Math.PI * Math.min(1, s.t / s.dur)), 0.7);
        this.open_ += (want - this.open_) * Math.min(1, dt * 40);
        if (s.t >= s.dur) this.syl = null;
      } else this.open_ += ((g.mouth || 0) - this.open_) * Math.min(1, dt * 12);
    }

    update(dt) {
      const p = this.player;
      if (!p || this.lost) return;
      const s = this.state, e = this.expr, k = 1 - Math.exp(-dt * 11);
      for (const n in REST) e[n] += ((this.goal[n] === undefined ? REST[n] : this.goal[n]) - e[n]) * k;
      this._mouth(dt);
      const set = (id, v) => p.setParameter(id, v), pair = (a, b, v) => { set(a, v); set(b, v); };
      const yaw = lim(s.look[0] * 26, -30, 30), swing = s.hairSwing;
      set("ParamAngleX", yaw);
      set("ParamAngleY", lim(-s.look[1] * 16, -20, 20));
      set("ParamAngleZ", lim(-s.headRot * DEG * 1.2 + swing * 24, -30, 30));
      set("ParamBodyAngleX", yaw * 0.08);
      set("ParamBodyAngleZ", lim(-s.bodyRot * DEG * 1.6 + swing * 26, -10, 10)); // 拖着走时身体跟着晃
      set("ParamBreath", lim(s.breath, 0, 1));
      // 眼珠除了看鼠标，还稍微看向转头方向，侧脸才自然
      set("ParamEyeBallX", lim(s.eye[0] * 0.75 + yaw / 100 + e.ex, -1, 1));
      // 往下看时上眼皮会跟着压低，幅度大了像在瞪人，所以只给一小半
      set("ParamEyeBallY", lim(-s.eye[1] * (s.eye[1] > 0 ? 0.3 : 0.75) + e.ey, -1, 1));
      const open = e.eye * (1 - s.blink);
      set("ParamEyeLOpen", open * (1 - e.wink)); set("ParamEyeROpen", open);
      set("ParamEyeLSmile", Math.max(e.smile, e.wink)); set("ParamEyeRSmile", e.smile);
      // 笑眼 = 闭着的眼睛 + 弯弧，所以笑的时候也要把眼睛合上
      if (e.smile > 0.02) { set("ParamEyeLOpen", open * (1 - e.smile)); set("ParamEyeROpen", open * (1 - e.smile)); }
      set("ParamBrowLY", lim(e.browY + e.browD, -1, 1)); set("ParamBrowRY", lim(e.browY - e.browD * 0.4, -1, 1));
      pair("ParamBrowLAngle", "ParamBrowRAngle", e.browA);
      set("ParamCheek", e.cheek); set("ParamGloom", e.gloom);
      set("ParamMouthForm", e.form * (this.syl ? 0.6 : 1));
      set("ParamMouthShape", this.shape);
      set("ParamMouthOpenY", lim(this.open_, 0, 1));
      p.update(dt);
    }

    render() {
      if (!this.player || this.lost) return;
      const s = this.state, [ox, oy] = s.bodyOff, [sx, sy] = s.bodyScale;
      // 跳、压扁、转圈：以脚底为支点移动整张画面
      const still = Math.abs(ox) + Math.abs(oy) + Math.abs(sx - 1) + Math.abs(sy - 1) < 1e-4;
      this.canvas.style.transform = still ? "" : `translate(${(ox * 100).toFixed(3)}%, ${(oy * 100).toFixed(3)}%) scale(${sx.toFixed(4)}, ${sy.toFixed(4)})`;
      this.player.draw();
    }

    /** 画布里的一个像素（CSS）对应模型里多少 */
    _fit(w, h) { const p = this.player; return Math.min(w / p.width, h / p.height) * Z; }

    /** 图上的位置（0~1）→ 画布内的比例坐标，用于定位脸、气泡 */
    uvToCanvas(u, v) {
      const p = this.player, w = this.canvas.clientWidth, h = this.canvas.clientHeight;
      if (!p || !w || !h) return [u, v];
      const k = this._fit(w, h);
      return [0.5 + (u - 0.5) * p.width * k / w, 0.5 + (v - 0.5) * p.height * k / h];
    }

    /** 点击判定：画布 CSS 坐标 → 点到了哪个部位；没点到返回 false */
    hit(x, y, w, h) {
      if (!this.player) return false;
      const p = this.player, k = this._fit(w, h), X = (x - w / 2) / k + p.width / 2, Y = (y - h / 2) / k + p.height / 2, r = 3 / k;
      const list = this._visible();
      // 先看正中，没有再看周围 3 像素，细发梢和衣角也好点
      for (const [dx, dy] of [[0, 0], [r, 0], [-r, 0], [0, r], [0, -r]]) { const f = this._pick(list, X + dx, Y + dy); if (f) return f; }
      return false;
    }

    /** 调试用：图上的位置（0~1）→ 部位 */
    at(u, v) { return this.player ? this._pick(this._visible(), u * this.player.width, v * this.player.height) : false; }

    /** 正在显示的部件，从最上面一层往下排 */
    _visible() {
      const p = this.player, rt = p.rt, n = Math.min(rt.p2l_render_commands(p.rig, p.commandsPointer, p.commandCapacity), p.commandCapacity);
      return [...new Int32Array(rt.memory.buffer, p.commandsPointer, n)].filter((m) => m >= 0 && this.part[m] !== undefined && rt.p2l_mesh_opacity(p.rig, m) > 0.05).reverse()
        .map((m) => {
          const v = p.meshVertices(m);
          let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
          for (let i = 0; i < v.length; i += 2) { x0 = Math.min(x0, v[i]); x1 = Math.max(x1, v[i]); y0 = Math.min(y0, v[i + 1]); y1 = Math.max(y1, v[i + 1]); }
          return { m, v, x0, y0, x1, y1 };
        });
    }

    _pick(list, X, Y) {
      const p = this.player;
      for (const { m, v, x0, y0, x1, y1 } of list) {
        if (X < x0 || X > x1 || Y < y0 || Y > y1) continue;
        const { indices, uvs, texture } = p.meshes[m], map = this.alpha[texture], rest = this.rest[m];
        for (let t = 0; t < indices.length; t += 3) {
          const a = indices[t] * 2, b = indices[t + 1] * 2, c = indices[t + 2] * 2;
          const d = (v[b + 1] - v[c + 1]) * (v[a] - v[c]) + (v[c] - v[b]) * (v[a + 1] - v[c + 1]);
          if (!d) continue;
          const i = ((v[b + 1] - v[c + 1]) * (X - v[c]) + (v[c] - v[b]) * (Y - v[c + 1])) / d;
          const j = ((v[c + 1] - v[a + 1]) * (X - v[c]) + (v[a] - v[c]) * (Y - v[c + 1])) / d, l = 1 - i - j;
          if (i < 0 || j < 0 || l < 0) continue;
          const mix = (q, o) => q[a + o] * i + q[b + o] * j + q[c + o] * l;
          const px = lim(Math.floor(mix(uvs, 0) * map.w), 0, map.w - 1), py = lim(Math.floor(mix(uvs, 1) * map.h), 0, map.h - 1);
          if (map.a[py * map.w + px] < 60) continue;
          const u = mix(rest, 0) / p.width, w = mix(rest, 1) / p.height;
          return { u, v: w, part: this.part[m] || bodyPart(u, w) };
        }
      }
      return false;
    }
  }
  LiveRig.EXPR = EXPR;
  return LiveRig;
})();
