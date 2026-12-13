// Live2D 风格的网格变形渲染器（WebGL1），WebGL 不可用时退回 Canvas2D。
// 两种画法：
//   单图：一张立绘铺在 COLS×ROWS 的网格上，顶点着色器按区域做头部转动、呼吸、头发/裙摆摆动、整体变换。
//   分层：拆过层的姿势（scripts/build_layers.py），每层一张网格，各自带视差（前发 > 五官 > 脸 > 后发）、
//         是否随头转、头发/裙摆摆动；眼珠单独偏移并裁剪在眼白里。先画到离屏缓冲，再整体淡入淡出。
// 两种画法共用同一套顶点变换，所以腿长、呼吸、整体动作完全一致。
(function () {
  const COLS = 40, ROWS = 96;
  const LEG_REF = 0.23; // 画布加高量 ≈ LEG_REF × (腿长倍率 - 1)
  // 分层视差：look=±1 时，par=1 的层平移 headRadius × GAIN（x / y）
  const PAR_GAIN = [0.15, 0.10];
  const HEAD_MODE = { none: 0, rigid: 1, fade: 2 };

  // 腰线以下分摊拉伸：legs = [腰线, 裙摆下沿, 袜口, 脚踝]（相对图高），k = 腿长倍率。
  // 裙子拉 1+0.25(k-1)，腿拉 k，袜口和鞋子不动；脚底不动，上面整体上移。JS 与着色器同一公式。
  function legParams(legs, k) {
    if (!legs || k <= 1.001) return null;
    return { w: legs[0], t: legs[1], s: legs[2], b: legs[3], k1: 1 + 0.25 * (k - 1), k2: k };
  }
  function sv(v, L) {
    if (!L) return v;
    if (v >= L.s) return v;
    const yt = L.s - (L.s - L.t) * L.k2;
    if (v >= L.t) return L.s - (L.s - v) * L.k2;
    if (v >= L.w) return yt - (L.t - v) * L.k1;
    return v - ((L.s - L.t) * (L.k2 - 1) + (L.t - L.w) * (L.k1 - 1));
  }
  function svInv(y, L) {
    if (!L) return y;
    if (y >= L.s) return y;
    const yt = L.s - (L.s - L.t) * L.k2;
    if (y >= yt) return L.s - (L.s - y) / L.k2;
    const yw = yt - (L.t - L.w) * L.k1;
    if (y >= yw) return L.t - (yt - y) / L.k1;
    return y + ((L.s - L.t) * (L.k2 - 1) + (L.t - L.w) * (L.k1 - 1));
  }
  const PAD = 0.07; // 画布四周留白，避免变形后被裁切

  const VS = `
attribute vec2 aUV;        // 网格坐标 0~1（单图 = 整张图；分层 = 这一层的矩形）
uniform vec4 uRect;        // 这一层在原图里的 uv 矩形（单图为 0,0,1,1）
uniform float uA;          // 图片高宽比
uniform vec2 uNeck, uFace, uAnchor;
uniform float uHeadR, uHairFrom, uSkirtFrom;
uniform float uHeadRot, uBreath, uTime, uWave, uHairSwing, uSkirtSwing;
uniform vec2 uLook;
uniform float uBodyRot;
uniform vec2 uBodyScale, uBodyOff;
uniform float uK;          // 1/(1+2*PAD)
uniform vec4 uLeg;         // 腰线、裙摆下沿、袜口、脚踝
uniform vec2 uLegK;        // 裙子 / 腿 的拉伸倍率（1 = 不拉伸）
uniform float uD;          // 画布比图片多出的高度比例
uniform float uHeadMode;   // <0 单图按区域；0 不随头；1 整块随头；2 脖子以上随头、往下渐弱
uniform vec2 uLookGain;    // 看向鼠标时的平移量（相对 headRadius）
uniform vec2 uEyeOff;      // 眼珠偏移（原图 uv）
uniform vec4 uMaskRect;    // 眼白层的矩形（眼珠裁剪用）
uniform float uHairAmp, uSkirtAmp;
varying vec2 vUV;
varying vec2 vMask;
mat2 rot(float a){ float c=cos(a), s=sin(a); return mat2(c,-s,s,c); }
float sv(float v){
  float w = uLeg.x, t = uLeg.y, s = uLeg.z;
  if (v >= s) return v;
  float yt = s - (s - t) * uLegK.y;
  if (v >= t) return s - (s - v) * uLegK.y;
  if (v >= w) return yt - (t - v) * uLegK.x;
  return v - ((s - t) * (uLegK.y - 1.0) + (t - w) * (uLegK.x - 1.0));
}
void main(){
  vUV = aUV;
  vec2 uv = mix(uRect.xy, uRect.zw, aUV) + uEyeOff;
  vMask = (uv - uMaskRect.xy) / (uMaskRect.zw - uMaskRect.xy);
  vec2 p = vec2(uv.x, sv(uv.y)*uA);
  vec2 neck = vec2(uNeck.x, sv(uNeck.y)*uA);
  vec2 face = vec2(uFace.x, sv(uFace.y)*uA);
  float R = uHeadR;

  // 头部权重
  float wH;
  if (uHeadMode < 0.0) {
    // 单图：脖子以上，并且横向离脸不太远（长发的下半部分不跟着整头转）
    float above = smoothstep(uNeck.y + 0.04, uNeck.y - 0.05, uv.y);
    float near = 1.0 - smoothstep(R*1.2, R*2.4, abs(p.x - face.x));
    wH = above * near;
  } else if (uHeadMode < 0.5) {
    wH = 0.0;
  } else if (uHeadMode < 1.5) {
    wH = 1.0;
  } else {
    wH = smoothstep(uNeck.y + 0.12, uNeck.y - 0.02, uv.y);
  }

  // 头部：以脖子为轴的刚体小角度转动 + 看向鼠标的平移（分层时各层平移量不同 = 视差）
  p = neck + rot(uHeadRot * wH) * (p - neck);
  p += uLook * R * uLookGain * wH;

  // 呼吸：胸口以上轻微上提、肩膀微微展开
  float chest = smoothstep(1.0, uNeck.y, uv.y);
  float above2 = smoothstep(uNeck.y + 0.04, uNeck.y - 0.05, uv.y);
  p.y -= uBreath * 0.010 * uA * chest;
  p.x += (p.x - 0.5) * uBreath * 0.006 * smoothstep(uNeck.y + 0.25, uNeck.y, uv.y) * (1.0 - above2);

  // 头发：两侧、越往下摆动越大
  float side = smoothstep(0.10, 0.40, abs(uv.x - uFace.x));
  float down = smoothstep(uHairFrom, 1.0, uv.y);
  float hair = side * down * uHairAmp;
  p.x += (sin(uTime*1.15 + uv.y*5.0) * 0.010 * uWave + uHairSwing * 0.05) * hair;
  p.y += sin(uTime*0.9 + uv.x*6.0) * 0.003 * uWave * hair;

  // 裙摆
  float sk = smoothstep(uSkirtFrom, 1.0, uv.y) * uSkirtAmp;
  p.x += (sin(uTime*0.85 + uv.x*4.0) * 0.005 * uWave + uSkirtSwing * 0.03) * sk;

  // 整体变换（以脚底中心为锚点）
  vec2 anc = vec2(uAnchor.x, uAnchor.y*uA);
  vec2 q = (p - anc) * uBodyScale;
  q = rot(uBodyRot) * q;
  p = anc + q + vec2(uBodyOff.x, uBodyOff.y*uA);

  float cy = (p.y/uA + uD) / (1.0 + uD);
  vec2 clip = vec2((p.x - 0.5) * 2.0, -(cy - 0.5) * 2.0) * uK;
  gl_Position = vec4(clip, 0.0, 1.0);
}`;

  // 预乘 alpha。C=眨眼贴片、D=张嘴贴片（单图用）；M=眼白遮罩（分层的眼珠用）
  const FS = `
precision mediump float;
uniform sampler2D uTexA, uTexB, uTexC, uTexD, uTexM;
uniform float uMix, uAlpha, uBlink, uMouth, uMaskOn;
varying vec2 vUV;
varying vec2 vMask;
void main(){
  vec4 a = texture2D(uTexA, vUV);
  if (uBlink > 0.001) { vec4 c = texture2D(uTexC, vUV) * uBlink; a = c + a * (1.0 - c.a); }
  if (uMouth > 0.001) { vec4 d = texture2D(uTexD, vUV) * uMouth; a = d + a * (1.0 - d.a); }
  if (uMaskOn > 0.5) {
    vec2 m = step(vec2(0.0), vMask) * step(vMask, vec2(1.0));
    a *= texture2D(uTexM, vMask).a * m.x * m.y;
  }
  vec4 b = texture2D(uTexB, vUV);
  gl_FragColor = mix(a, b, uMix) * uAlpha;
}`;

  // 离屏缓冲 → 画布（整张贴回去，带整体透明度）
  const VS_COPY = `
attribute vec2 aUV;
varying vec2 vT;
void main(){ vT = vec2(aUV.x, 1.0 - aUV.y); gl_Position = vec4(aUV.x * 2.0 - 1.0, 1.0 - aUV.y * 2.0, 0.0, 1.0); }`;
  const FS_COPY = `
precision mediump float;
uniform sampler2D uTex;
uniform float uAlpha;
varying vec2 vT;
void main(){ gl_FragColor = texture2D(uTex, vT) * uAlpha; }`;

  class Rig {
    constructor(canvas) {
      this.canvas = canvas;
      this.textures = new Map(); // url -> {tex|img, mask}
      this.layerTex = new Map(); // 分层图层的纹理（不参与 LRU）
      this.cur = null; this.next = null; this.mix = 0; this.fade = 0;
      this.rigCfg = { neck: [0.5, 0.3], face: [0.5, 0.17], headRadius: 0.2, hairFrom: 0.12, skirtFrom: 0.62, anchor: [0.5, 1] };
      this.aspect = 1.5;
      this.legK = 1;            // 腿长倍率（设置）
      this.state = {
        headRot: 0, look: [0, 0], eye: [0, 0], breath: 0, wave: 1, hairSwing: 0, skirtSwing: 0,
        bodyRot: 0, bodyScale: [1, 1], bodyOff: [0, 0], alpha: 1, blink: 0, mouth: 0,
      };
      this.gl = null;
      try {
        this.gl = canvas.getContext("webgl", { premultipliedAlpha: true, alpha: true, antialias: true });
      } catch { this.gl = null; }
      if (this.gl) this._initGL();
      else this.ctx2d = canvas.getContext("2d");
      canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); this.lost = true; });
      canvas.addEventListener("webglcontextrestored", () => {
        this.lost = false;
        this._initGL();
        for (const [, t] of this.textures) t.tex = this._upload(t.img);
        for (const [, t] of this.layerTex) t.tex = this._upload(t.img);
      });
    }

    get mode() { return this.gl ? "webgl" : "canvas2d"; }

    _initGL() {
      const gl = this.gl;
      const sh = (type, src) => {
        const s = gl.createShader(type);
        gl.shaderSource(s, src);
        gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
        return s;
      };
      const program = (vs, fs) => {
        const p = gl.createProgram();
        gl.attachShader(p, sh(gl.VERTEX_SHADER, vs));
        gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs));
        gl.bindAttribLocation(p, 0, "aUV"); // 两个程序共用同一份网格
        gl.linkProgram(p);
        if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
        const u = {};
        const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
        for (let i = 0; i < n; i++) {
          const info = gl.getActiveUniform(p, i);
          u[info.name] = gl.getUniformLocation(p, info.name);
        }
        return { p, u };
      };
      const main = program(VS, FS);
      this.prog = main.p; this.u = main.u;
      const copy = program(VS_COPY, FS_COPY);
      this.copyProg = copy.p; this.cu = copy.u;
      // 网格
      const verts = [];
      for (let y = 0; y <= ROWS; y++) for (let x = 0; x <= COLS; x++) verts.push(x / COLS, y / ROWS);
      const idx = [];
      for (let y = 0; y < ROWS; y++) for (let x = 0; x < COLS; x++) {
        const i = y * (COLS + 1) + x;
        idx.push(i, i + 1, i + COLS + 1, i + 1, i + COLS + 2, i + COLS + 1);
      }
      const vb = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, vb);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(verts), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      const ib = gl.createBuffer();
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(idx), gl.STATIC_DRAW);
      this.count = idx.length;
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.useProgram(this.prog);
      gl.uniform1i(this.u.uTexA, 0);
      gl.uniform1i(this.u.uTexB, 1);
      gl.uniform1i(this.u.uTexC, 2);
      gl.uniform1i(this.u.uTexD, 3);
      gl.uniform1i(this.u.uTexM, 4);
      gl.useProgram(this.copyProg);
      gl.uniform1i(this.cu.uTex, 0);
      this.fbo = null; this.fboW = 0; this.fboH = 0;
    }

    _upload(img) {
      const gl = this.gl;
      if (!gl) return null;
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      return t;
    }

    async load(url) {
      if (this.textures.has(url)) return this.textures.get(url);
      const img = new Image();
      img.src = url;
      await img.decode();
      // 低分辨率 alpha 遮罩，用于点击判定（透明处鼠标穿透）
      const mw = 96, mh = Math.round(96 * img.height / img.width);
      const c = document.createElement("canvas");
      c.width = mw; c.height = mh;
      const cx = c.getContext("2d", { willReadFrequently: true });
      cx.drawImage(img, 0, 0, mw, mh);
      const data = cx.getImageData(0, 0, mw, mh).data;
      const mask = new Uint8Array(mw * mh);
      for (let i = 0; i < mask.length; i++) mask[i] = data[i * 4 + 3];
      // 头顶位置（第一行不透明像素），用于把气泡放在头上
      let topRow = 0;
      outer: for (let y = 0; y < mh; y++) for (let x = 0; x < mw; x++) if (mask[y * mw + x] > 60) { topRow = y; break outer; }
      const entry = { img, tex: this._upload(img), mask, mw, mh, topV: topRow / mh };
      this.textures.set(url, entry);
      if (this.textures.size > 60) {
        // 简单 LRU：删最早的（当前显示的图和它的贴片除外）
        const keep = new Set([this.cur, this.next, entry]);
        for (const e2 of [this.cur, this.next]) if (e2 && e2.parts) Object.values(e2.parts).forEach((p) => keep.add(p));
        for (const [k, v] of this.textures) {
          if (!keep.has(v)) {
            for (const e2 of this.textures.values()) if (e2.parts) for (const pk in e2.parts) if (e2.parts[pk] === v) delete e2.parts[pk]; if (this.gl && v.tex) this.gl.deleteTexture(v.tex); this.textures.delete(k); break; }
        }
      }
      return entry;
    }

    async _loadLayer(url) {
      if (this.layerTex.has(url)) return this.layerTex.get(url);
      const img = new Image();
      img.src = url;
      await img.decode();
      const t = { img, tex: this._upload(img) };
      this.layerTex.set(url, t);
      return t;
    }

    /** 分层数据：spec = manifest 里的 {layers, eye}，resolve(rel) → url */
    async _loadLayered(spec, resolve) {
      if (!this.gl || !spec || !spec.layers || !spec.layers.length) return null;
      const layers = await Promise.all(spec.layers.map(async (L) => {
        const t = await this._loadLayer(resolve(L.file));
        return {
          name: L.name, tex: t, rect: L.rect,
          headMode: HEAD_MODE[L.head] ?? 0,
          par: L.par || 0, hair: L.hair || 0, skirt: L.skirt || 0,
        };
      }));
      return { layers, eye: spec.eye || [0, 0], white: layers.find((L) => L.name === "eyewhite") || null };
    }

    setRig(rig, aspect) {
      this.rigCfg = { ...this.rigCfg, ...rig };
      this.aspect = aspect;
    }

    /** 切换图片（交叉淡化）。overlays: {blink?: url, mouth?: url}；layered: {spec, resolve}（拆过层的姿势） */
    async show(url, ms = 280, overlays = null, legs = null, layered = null) {
      const e = await this.load(url);
      e.legs = legs;
      if (overlays && !e.parts) {
        e.parts = {};
        for (const k of ["blink", "mouth"]) {
          if (overlays[k]) { try { e.parts[k] = await this.load(overlays[k]); } catch { /* 贴片可选 */ } }
        }
      }
      if (layered && e.layered === undefined) {
        try { e.layered = await this._loadLayered(layered.spec, layered.resolve); }
        catch (err) { console.error("分层素材加载失败，改用单图", err); e.layered = null; }
      }
      if (!this.cur) { this.cur = e; this.mix = 0; return; }
      if (e === this.cur && !this.next) return;
      if (this.next) { this.cur = this.mix > 0.5 ? this.next : this.cur; }
      this.next = e;
      this.mix = 0;
      this.fade = ms / 1000;
    }

    update(dt) {
      if (this.next) {
        this.mix += this.fade > 0 ? dt / this.fade : 1;
        if (this.mix >= 1) { this.cur = this.next; this.next = null; this.mix = 0; }
      }
    }

    /** 腿长倍率（1 = 原样）。enabled=false 时（形象没有腿部数据）不加高画布 */
    setLegStretch(k, enabled) {
      this.legK = enabled ? Math.max(1, Math.min(1.5, k || 1)) : 1;
      this.D = LEG_REF * (this.legK - 1);
    }

    /** 画布高宽比相对图片的放大倍数（主进程据此决定窗口高度） */
    get heightFactor() { return 1 + (this.D || 0); }

    _shown() { return this.next && this.mix > 0.5 ? this.next : this.cur; }

    _legs(e = this._shown()) {
      return e ? legParams(e.legs, this.legK) : null;
    }

    /** 当前显示的是不是分层姿势（调试 / 测试用） */
    get layeredActive() { const e = this._shown(); return !!(e && e.layered); }

    /** 图片 uv → 画布内的比例坐标（0~1），用于定位脸、气泡等 */
    uvToCanvas(u, v) {
      const k = 1 / (1 + 2 * PAD), D = this.D || 0;
      const cy = (sv(v, this._legs()) + D) / (1 + D);
      return [0.5 + (u - 0.5) * k, 0.5 + (cy - 0.5) * k];
    }

    /** 当前图头顶的 v 坐标 */
    get topV() {
      const e = this._shown();
      return e ? e.topV : 0;
    }

    /** 点击判定：画布 CSS 坐标 → 是否点在角色身上（忽略呼吸摆动等小变形） */
    hit(x, y, w, h) {
      const e = this._shown();
      if (!e) return false;
      const k = 1 / (1 + 2 * PAD), D = this.D || 0;
      const u = ((x / w - 0.5) / k) + 0.5;
      const cy = ((y / h - 0.5) / k) + 0.5;
      const v = svInv(cy * (1 + D) - D, legParams(e.legs, this.legK));
      if (u < 0 || u >= 1 || v < 0 || v >= 1) return false;
      // 取周围一小块的最大 alpha，让边缘更好点
      let a = 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const mx = Math.min(e.mw - 1, Math.max(0, Math.floor(u * e.mw) + dx));
        const my = Math.min(e.mh - 1, Math.max(0, Math.floor(v * e.mh) + dy));
        a = Math.max(a, e.mask[my * e.mw + mx]);
      }
      return a > 40 ? { u, v } : false;
    }

    render(time) {
      const c = this.canvas;
      if (this.gl && !this.lost) this._renderGL(time);
      else if (this.ctx2d) this._render2D();
      return c;
    }

    _renderGL(time) {
      const gl = this.gl;
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, this.canvas.width, this.canvas.height);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      const A = this.cur, B = this.next, s = this.state;
      if (!A) return;
      if (!A.layered && !(B && B.layered)) {
        // 两张都是单图：着色器里交叉淡化（和以前完全一样）
        this._drawSingle(A, B, B ? this.mix : 0, s.alpha, time);
        return;
      }
      // 涉及分层姿势：各自画完整的一张，再按淡入淡出叠在一起
      if (B) {
        this._drawEntry(A, s.alpha * (1 - this.mix), time);
        this._drawEntry(B, s.alpha * this.mix, time);
      } else {
        this._drawEntry(A, s.alpha, time);
      }
    }

    _drawEntry(e, alpha, time) {
      if (alpha <= 0.003) return;
      if (e.layered) this._drawLayered(e, alpha, time);
      else this._drawSingle(e, null, 0, alpha, time);
    }

    /** 所有层共用的参数（骨骼、动作状态、腿长） */
    _setCommon(e, time) {
      const gl = this.gl, u = this.u, s = this.state, r = this.rigCfg;
      gl.useProgram(this.prog);
      gl.uniform1f(u.uA, this.aspect);
      gl.uniform2f(u.uNeck, r.neck[0], r.neck[1]);
      gl.uniform2f(u.uFace, r.face[0], r.face[1]);
      gl.uniform2f(u.uAnchor, r.anchor[0], r.anchor[1]);
      gl.uniform1f(u.uHeadR, r.headRadius);
      gl.uniform1f(u.uHairFrom, r.hairFrom);
      gl.uniform1f(u.uSkirtFrom, r.skirtFrom);
      gl.uniform1f(u.uHeadRot, s.headRot);
      gl.uniform2f(u.uLook, s.look[0], s.look[1]);
      gl.uniform1f(u.uBreath, s.breath);
      gl.uniform1f(u.uTime, time);
      gl.uniform1f(u.uWave, s.wave);
      gl.uniform1f(u.uHairSwing, s.hairSwing);
      gl.uniform1f(u.uSkirtSwing, s.skirtSwing);
      gl.uniform1f(u.uBodyRot, s.bodyRot);
      gl.uniform2f(u.uBodyScale, s.bodyScale[0], s.bodyScale[1]);
      gl.uniform2f(u.uBodyOff, s.bodyOff[0], s.bodyOff[1]);
      gl.uniform1f(u.uK, 1 / (1 + 2 * PAD));
      const L = this._legs(e);
      if (L) { gl.uniform4f(u.uLeg, L.w, L.t, L.s, L.b); gl.uniform2f(u.uLegK, L.k1, L.k2); }
      else { gl.uniform4f(u.uLeg, 0, 0, 0, 1); gl.uniform2f(u.uLegK, 1, 1); }
      gl.uniform1f(u.uD, this.D || 0);
    }

    /** 单图画法。B 不为空时在着色器里和 B 交叉淡化 */
    _drawSingle(A, B, mix, alpha, time) {
      const gl = this.gl, u = this.u, s = this.state;
      this._setCommon(mix > 0.5 && B ? B : A, time);
      gl.uniform4f(u.uRect, 0, 0, 1, 1);
      gl.uniform1f(u.uHeadMode, -1);
      gl.uniform2f(u.uLookGain, 0.025, 0.025);
      gl.uniform2f(u.uEyeOff, 0, 0);
      gl.uniform4f(u.uMaskRect, 0, 0, 1, 1);
      gl.uniform1f(u.uMaskOn, 0);
      gl.uniform1f(u.uHairAmp, 1);
      gl.uniform1f(u.uSkirtAmp, 1);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, A.tex);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, (B || A).tex);
      const parts = A.parts || {};
      const fadeOut = B ? 1 - mix : 1;
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, parts.blink ? parts.blink.tex : A.tex);
      gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, parts.mouth ? parts.mouth.tex : A.tex);
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, A.tex);
      gl.uniform1f(u.uBlink, parts.blink ? s.blink * fadeOut : 0);
      gl.uniform1f(u.uMouth, parts.mouth ? s.mouth * fadeOut : 0);
      gl.uniform1f(u.uMix, B ? mix : 0);
      gl.uniform1f(u.uAlpha, alpha);
      gl.drawElements(gl.TRIANGLES, this.count, gl.UNSIGNED_SHORT, 0);
    }

    _ensureFBO() {
      const gl = this.gl, w = this.canvas.width, h = this.canvas.height;
      if (this.fbo && this.fboW === w && this.fboH === h) return;
      if (this.fbo) { gl.deleteFramebuffer(this.fbo); gl.deleteTexture(this.fboTex); }
      this.fboTex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, this.fboTex);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      this.fbo = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.fboTex, 0);
      this.fboW = w; this.fboH = h;
    }

    /** 分层画法：各层画进离屏缓冲，再整张贴到画布上 */
    _drawLayered(e, alpha, time) {
      const gl = this.gl, u = this.u, s = this.state, R = e.layered;
      this._ensureFBO();
      gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo);
      gl.viewport(0, 0, this.fboW, this.fboH);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      this._setCommon(e, time);
      gl.uniform1f(u.uMix, 0);
      gl.uniform1f(u.uBlink, 0);
      gl.uniform1f(u.uMouth, 0);
      const white = R.white;
      gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, white ? white.tex.tex : R.layers[0].tex.tex);
      const eye = s.eye || [0, 0];
      for (const L of R.layers) {
        let a = 1;
        if (L.name === "blink") a = s.blink;
        else if (L.name === "mouth_open") a = s.mouth;
        if (a <= 0.003) continue;
        const iris = L.name === "irides" && white;
        gl.uniform4f(u.uRect, L.rect[0], L.rect[1], L.rect[2], L.rect[3]);
        gl.uniform1f(u.uHeadMode, L.headMode);
        gl.uniform2f(u.uLookGain, PAR_GAIN[0] * L.par, PAR_GAIN[1] * L.par);
        gl.uniform2f(u.uEyeOff, iris ? eye[0] * R.eye[0] : 0, iris ? eye[1] * R.eye[1] : 0);
        if (iris) gl.uniform4f(u.uMaskRect, white.rect[0], white.rect[1], white.rect[2], white.rect[3]);
        else gl.uniform4f(u.uMaskRect, 0, 0, 1, 1);
        gl.uniform1f(u.uMaskOn, iris ? 1 : 0);
        gl.uniform1f(u.uHairAmp, L.hair);
        gl.uniform1f(u.uSkirtAmp, L.skirt);
        gl.uniform1f(u.uAlpha, a);
        const t = L.tex.tex;
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t);
        gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, t);
        gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, t);
        gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, t);
        gl.drawElements(gl.TRIANGLES, this.count, gl.UNSIGNED_SHORT, 0);
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, this.canvas.width, this.canvas.height);
      gl.useProgram(this.copyProg);
      gl.uniform1f(this.cu.uAlpha, alpha);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.fboTex);
      gl.drawElements(gl.TRIANGLES, this.count, gl.UNSIGNED_SHORT, 0);
    }

    // 退化模式：只做整体变换和淡化
    _render2D() {
      const ctx = this.ctx2d, c = this.canvas, s = this.state, r = this.rigCfg;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, c.width, c.height);
      if (!this.cur) return;
      const k = 1 / (1 + 2 * PAD), D = this.D || 0;
      const w = c.width * k, h = c.height * k / (1 + D);
      const x0 = (c.width - w) / 2, y0 = (c.height - c.height * k) / 2 + c.height * k - h;
      const ax = x0 + r.anchor[0] * w, ay = y0 + r.anchor[1] * h;
      ctx.translate(ax + s.bodyOff[0] * w, ay + s.bodyOff[1] * h);
      ctx.rotate(s.bodyRot + s.headRot * 0.2);
      ctx.scale(s.bodyScale[0], s.bodyScale[1] * (1 + s.breath * 0.004));
      ctx.translate(-ax, -ay);
      ctx.globalAlpha = s.alpha;
      ctx.drawImage(this.cur.img, x0, y0, w, h);
      if (this.next) { ctx.globalAlpha = s.alpha * this.mix; ctx.drawImage(this.next.img, x0, y0, w, h); }
      ctx.globalAlpha = 1;
    }
  }

  Rig.PAD = PAD;
  window.Rig = Rig;
})();
