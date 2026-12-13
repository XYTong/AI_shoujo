// 主进程和渲染进程共用的表情 / 动作词表（UMD）
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.PetVocab = factory();
})(typeof self !== "undefined" ? self : this, function () {
  const EMOTIONS = {
    neutral: "平静", smile: "微笑", happy: "开心", laugh: "大笑", gentle: "温柔",
    blush: "害羞", love: "心动", pout: "鼓脸", angry: "生气", sad: "难过", cry: "哭泣",
    teary: "感动", surprised: "惊讶", shocked: "震惊", thinking: "思考", confused: "疑惑",
    smug: "得意", ojou: "大小姐笑", sleepy: "困倦", wink: "眨眼", idea: "灵光一闪",
    nervous: "紧张", determined: "认真", tsundere: "傲娇", shush: "嘘", dark: "黑化微笑",
    exasperated: "无奈",
  };
  const MOTIONS = {
    nod: "点头", shake: "摇头", tilt: "歪头", bounce: "开心弹跳", hop: "小跳",
    bow: "鞠躬", sway: "摇摆", shiver: "发抖", droop: "垂头", lean: "前倾",
    wiggle: "扭捏", sigh: "叹气", spin: "转身", stretch: "伸懒腰",
  };
  return { EMOTIONS, MOTIONS };
});
