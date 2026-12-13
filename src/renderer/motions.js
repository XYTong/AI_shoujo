// 程序化动作库：每个动作返回在基础姿态上叠加的偏移量。t 为 0~1 的进度，I 为幅度（温和 < 1）。
window.PetMotions = (function () {
  const PI = Math.PI;
  const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const env = (t) => Math.sin(PI * t); // 渐入渐出
  const hold = (t, a = 0.18, b = 0.8) => ss(0, a, t) * (1 - ss(b, 1, t)); // 渐入-保持-渐出

  const M = {
    nod: { dur: 1.1, f: (t, I) => ({ lookY: 0.85 * I * Math.max(0, Math.sin(PI * 2 * 2 * t)) * env(t) + 0.1 * env(t), offY: 0.004 * I * env(t) }) },
    shake: { dur: 1.2, f: (t, I) => ({ lookX: 0.8 * I * Math.sin(PI * 2 * 2.5 * t) * env(t), headRot: -0.035 * I * Math.sin(PI * 2 * 2.5 * t) * env(t) }) },
    tilt: { dur: 1.8, f: (t, I) => ({ headRot: 0.15 * I * hold(t), lookX: 0.15 * hold(t), bodyRot: 0.015 * I * hold(t) }) },
    bounce: {
      dur: 1.1,
      f: (t, I) => {
        const b = Math.abs(Math.sin(PI * 2 * t));
        return { offY: -0.045 * I * b * env(t), sy: 1 + 0.02 * I * (b - 0.5) * env(t), sx: 1 - 0.01 * I * (b - 0.5) * env(t), lookY: -0.2 * env(t) };
      },
    },
    hop: {
      dur: 0.65,
      f: (t, I) => {
        const up = Math.sin(PI * t);
        const squash = Math.max(0, 1 - Math.abs(t - 0.02) * 12) + Math.max(0, 1 - Math.abs(t - 0.98) * 12);
        return { offY: -0.06 * I * up, sy: 1 - 0.035 * I * squash + 0.02 * I * up, sx: 1 + 0.025 * I * squash, lookY: -0.15 * up };
      },
    },
    bow: { dur: 2.2, f: (t, I) => ({ lookY: 1.0 * hold(t, 0.25, 0.72), offY: 0.018 * I * hold(t, 0.25, 0.72), sy: 1 - 0.03 * I * hold(t, 0.25, 0.72) }) },
    sway: { dur: 2.6, f: (t, I) => ({ bodyRot: 0.035 * I * Math.sin(PI * 2 * 1.5 * t) * env(t), headRot: -0.04 * I * Math.sin(PI * 2 * 1.5 * t) * env(t) }) },
    shiver: { dur: 1.0, f: (t, I) => ({ offX: 0.005 * I * Math.sin(PI * 2 * 15 * t) * env(t), sy: 1 - 0.01 * env(t) }) },
    droop: { dur: 2.8, f: (t, I) => ({ lookY: 0.75 * hold(t), headRot: 0.07 * I * hold(t), sy: 1 - 0.012 * I * hold(t), breath: -0.5 * hold(t) }) },
    lean: { dur: 2.2, f: (t, I) => ({ sx: 1 + 0.025 * I * hold(t), sy: 1 + 0.025 * I * hold(t), lookY: 0.25 * hold(t), offY: 0.005 * hold(t) }) },
    wiggle: { dur: 1.9, f: (t, I) => ({ bodyRot: 0.025 * I * Math.sin(PI * 2 * 3 * t) * env(t), headRot: 0.05 * I * hold(t), lookY: 0.35 * hold(t) }) },
    sigh: { dur: 2.2, f: (t, I) => ({ breath: 2.2 * I * Math.sin(PI * Math.min(1, t * 1.8)) * (t < 0.56 ? 1 : 0), lookY: 0.35 * hold(t, 0.4, 0.85), sy: 1 - 0.012 * I * hold(t, 0.45, 0.85) }) },
    spin: { dur: 1.1, f: (t) => ({ sx: Math.cos(PI * 2 * ss(0.05, 0.95, t)), offY: -0.02 * env(t) }) },
    stretch: { dur: 2.4, f: (t, I) => ({ sy: 1 + 0.04 * I * hold(t, 0.3, 0.7), sx: 1 - 0.02 * I * hold(t, 0.3, 0.7), lookY: -0.6 * hold(t, 0.3, 0.7), breath: 1.5 * hold(t, 0.3, 0.7) }) },
    // 说话时的轻微点头（循环）
    talk: { dur: 0.9, loop: true, f: (t, I) => ({ lookY: 0.12 * I * Math.sin(PI * 2 * t), headRot: 0.01 * Math.sin(PI * 2 * t * 0.5) }) },
  };

  function zero() { return { headRot: 0, lookX: 0, lookY: 0, bodyRot: 0, offX: 0, offY: 0, sx: 1, sy: 1, breath: 0 }; }

  /** 合并多个动作的偏移量（加法；缩放用乘法） */
  function combine(acc, d) {
    for (const k in d) {
      if (k === "sx" || k === "sy") acc[k] *= d[k];
      else acc[k] += d[k];
    }
    return acc;
  }

  return { M, zero, combine, ss };
})();
