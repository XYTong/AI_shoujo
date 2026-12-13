// 开发用：设置环境变量 PET_SNAPSHOT_DIR 后，自动依次切换表情 / 动作并截取桌宠窗口画面（带透明通道）。
// 正常使用时不会启用。
const fs = require("fs");
const path = require("path");

const STEPS = [
  { at: 2500, name: "01_idle" },
  { at: 3000, cmd: { type: "emotion", id: "happy" } },
  { at: 4000, name: "02_happy" },
  { at: 4200, cmd: { type: "motion", id: "tilt" } },
  { at: 4900, name: "03_tilt" },
  { at: 6500, cmd: { type: "emotion", id: "pout" } },
  { at: 6600, cmd: { type: "motion", id: "bow" } },
  { at: 7500, name: "04_pout_bow" },
  { at: 9000, cmd: { type: "say", text: "测试气泡：今天也要加油哦～", emotion: "blush", motion: "wiggle" } },
  { at: 10500, name: "05_say" },
  { at: 13000, cmd: { type: "special", id: "teacup" } },
  { at: 14200, name: "06_special" },
];
// 视线测试：模拟鼠标在角色左侧 / 右侧很远处
STEPS.push(
  { at: 15500, cursor: { x: -900, y: 150 } },
  { at: 17200, name: "09_look_left" },
  { at: 17400, cursor: { x: 1400, y: 150 } },
  { at: 19100, name: "10_look_right" },
);
// PET_SNAPSHOT_LOOK=1 时只做视线测试：停在常驻姿势，鼠标依次放到四个方向（拆层后的头 / 眼睛跟随）
// （启动问候会切一次表情，约 10 秒后回到常驻姿势再开始）；最后连拍抓眨眼和说话时的口型
const LOOK_STEPS = [
  { at: 11500, name: "l0_idle" },
  { at: 11600, cursor: { x: -900, y: 120 } },
  { at: 13600, name: "l1_left" },
  { at: 13700, cursor: { x: 1500, y: 120 } },
  { at: 15700, name: "l2_right" },
  { at: 15800, cursor: { x: 200, y: -700 } },
  { at: 17800, name: "l3_up" },
  { at: 17900, cursor: { x: 200, y: 1600 } },
  { at: 19900, name: "l4_down" },
  { at: 20000, cursor: { x: 300, y: 450 } },
  { at: 21000, burst: { name: "b", n: 70, every: 90 } },
  { at: 27500, cmd: { type: "say", text: "测试：说话的时候嘴巴会动哦～今天也要加油呀。", emotion: "smile" } },
  { at: 27700, burst: { name: "m", n: 20, every: 70 } },
];
// PET_SNAPSHOT_CHAT=1 时追加一轮对话测试（配合模拟服务器）
const CHAT_STEPS = [
  { at: 19500, chat: "你好呀，今天过得怎么样？" },
  { at: 20600, name: "07_chat_streaming" },
  { at: 24000, name: "08_chat_done" },
];

// PET_SNAPSHOT_PANEL=1 时打开设置面板，滚到「长期记忆」截一张
function panelShot(dir, { openPanel, getPanel } = {}) {
  if (!openPanel || !getPanel) return;
  setTimeout(() => openPanel("settings"), 1500);
  setTimeout(async () => {
    const p = getPanel();
    if (!p || p.isDestroyed()) return;
    await p.webContents.executeJavaScript('document.getElementById("mem-text").scrollIntoView({block:"center"})');
    await new Promise((r) => setTimeout(r, 400));
    const img = await p.webContents.capturePage();
    fs.writeFileSync(path.join(dir, "11_panel_memory.png"), img.toPNG());
  }, 4500);
}

// PET_SNAPSHOT_WELCOME=1（配合全新的 PET_USER_DATA）：截第一次启动弹出的欢迎页，再模拟点「去填 Key」截跳过去的设置页
function welcomeShot(dir, { getPanel } = {}) {
  if (!getPanel) return;
  const shot = async (name) => {
    const p = getPanel();
    if (!p || p.isDestroyed()) return false;
    const img = await p.webContents.capturePage();
    fs.writeFileSync(path.join(dir, name), img.toPNG());
    return true;
  };
  setTimeout(async () => {
    if (!(await shot("w1_welcome.png"))) return fs.writeFileSync(path.join(dir, "w_none.txt"), "没有弹出欢迎页");
    await getPanel().webContents.executeJavaScript('document.querySelector("[data-pick=key]").click()');
    await new Promise((r) => setTimeout(r, 900));
    await shot("w2_after_key.png");
  }, 6500);
}

// PET_SNAPSHOT_TOUCH=1：导出整张图的部位划分（regions.json），再模拟点几下：
// 摸头（走 AI）→ 冷却内戳身体（走本地台词）→ 冷却后连戳脸 3 下（走 AI，次数合并）
function touchShot(win, dir) {
  const js = (code) => win.webContents.executeJavaScript(code);
  const shot = async (name) => fs.writeFileSync(path.join(dir, name), (await win.webContents.capturePage()).toPNG());
  setTimeout(async () => {
    const grid = await js(`(() => { const out = []; for (let j = 0; j < 120; j++) { const row = []; for (let i = 0; i < 60; i++) row.push(window.__petRegion((i + 0.5) / 60, (j + 0.5) / 120)); out.push(row); } return out; })()`);
    fs.writeFileSync(path.join(dir, "regions.json"), JSON.stringify(grid));
  }, 2500);
  const at = (ms, fn) => setTimeout(fn, ms);
  at(3500, () => js("window.__petTouch(0.5, 0.02)"));
  at(4600, () => shot("t1_head_reacting.png"));
  at(6000, () => shot("t2_head_reply.png"));
  at(6500, () => js("window.__petTouch(0.5, 0.3)"));
  at(11000, () => shot("t3_body_local.png"));
  at(16000, () => js("(() => { const [u, v] = window.__petFace(); [0, 200, 400].forEach((t) => setTimeout(() => window.__petTouch(u, v + 0.01), t)); })()"));
  at(20000, () => shot("t4_face_x3_reply.png"));
}

function run(win, sendPet, dir, sendChat, extra) {
  if (process.env.PET_SNAPSHOT_TOUCH) { fs.mkdirSync(dir, { recursive: true }); touchShot(win, dir); return; }
  fs.mkdirSync(dir, { recursive: true });
  if (process.env.PET_SNAPSHOT_PANEL) panelShot(dir, extra);
  if (process.env.PET_SNAPSHOT_WELCOME) welcomeShot(dir, extra);
  // PET_SNAPSHOT_CHAR=gpt：启动后先切到这个角色再截图
  if (process.env.PET_SNAPSHOT_CHAR && extra && extra.switchCharacter) {
    setTimeout(() => extra.switchCharacter(process.env.PET_SNAPSHOT_CHAR), 300);
  }
  // PET_SNAPSHOT_EMOTION=blush：等启动问候的气泡消失后换成这个表情，鼠标放正前方，连拍几张（挑没在眨眼的）
  const emo = process.env.PET_SNAPSHOT_EMOTION;
  const EMO_STEPS = emo ? [
    { at: 11000, cursor: { x: 300, y: 450 } },
    // 同时给了 PET_SNAPSHOT_SAY 就带气泡说这句话
    { at: 11200, cmd: process.env.PET_SNAPSHOT_SAY ? { type: "say", text: process.env.PET_SNAPSHOT_SAY, emotion: emo } : { type: "emotion", id: emo } },
    // PET_SNAPSHOT_TYPED：输入框里填上这句（像是刚打完还没发出去）
    ...(process.env.PET_SNAPSHOT_TYPED ? [{ at: 11300, js: `{const i=document.getElementById("input");i.value=${JSON.stringify(process.env.PET_SNAPSHOT_TYPED)};}` }] : []),
    { at: 12500, burst: { name: "e", n: 6, every: 250 } },
  ] : [];
  const steps = emo ? EMO_STEPS : process.env.PET_SNAPSHOT_LOOK ? LOOK_STEPS
    : process.env.PET_SNAPSHOT_CHAT ? STEPS.concat(CHAT_STEPS) : STEPS;
  for (const s of steps) {
    setTimeout(async () => {
      if (!win || win.isDestroyed()) return;
      if (s.cmd) sendPet("pet:command", s.cmd);
      if (s.chat && sendChat) sendChat(s.chat);
      if (s.cursor) sendPet("pet:cursor", s.cursor);
      if (s.js) await win.webContents.executeJavaScript(s.js).catch(() => {});
      if (s.name) {
        const img = await win.webContents.capturePage();
        fs.writeFileSync(path.join(dir, s.name + ".png"), img.toPNG());
        const st = await win.webContents.executeJavaScript(
          "JSON.stringify({image: window.__petImage, layered: !!(window.__petRig && window.__petRig.layeredActive)})").catch(() => "?");
        fs.appendFileSync(path.join(dir, "state.txt"), `${s.name} ${st}\n`);
      }
      if (s.burst) {
        for (let i = 0; i < s.burst.n; i++) {
          if (win.isDestroyed()) return;
          const t0 = Date.now();
          const img = await win.webContents.capturePage();
          fs.writeFileSync(path.join(dir, `${s.burst.name}${String(i).padStart(2, "0")}.png`), img.toPNG());
          await new Promise((r) => setTimeout(r, Math.max(0, s.burst.every - (Date.now() - t0))));
        }
      }
    }, s.at);
  }
}

module.exports = { run };
