// 长期记忆：聊天时只带最近 N 轮对话；滑出这个窗口的旧对话，每攒够一批就让模型整理成一小段备忘，
// 之后每次聊天把备忘放进系统提示。备忘有字数上限，所以每句话只多几百 token；整理大约每 8 轮才做一次。
const fs = require("fs");
const path = require("path");

const MAX_CHARS = 500;               // 备忘字数上限
const BATCH = 16;                    // 攒够 16 句（约 8 轮）旧对话才整理一次
const MAX_PER_RUN = 60;              // 一次最多整理 60 句
const RETRY_MS = 10 * 60 * 1000;     // 整理失败后 10 分钟内不再重试

const summarizerSystem = (name = "Claude大小姐") => `你在帮桌宠角色「${name}」整理她的长期记忆。
输入是她现有的记忆备忘，以及一段较早的对话记录（「对方」是用户，「我」是${name}）。
请输出更新后的完整备忘，要求：
- 只记以后聊天用得上的事：对方的称呼和身份、喜欢和讨厌的东西、生活近况和计划、在意或烦恼的事、两人之间的约定、常聊的话题和小梗。
- 寒暄、一次性的闲聊、具体的知识问答内容不用记。
- 新旧信息冲突时以新的为准；过时的近况删掉或合并。
- 用简短的条目，每条一行，以「- 」开头，从${name}的视角写（例如「- 对方叫小林，是程序员，最近在赶项目」）。
- 提到对方时用「对方」或对方的名字，不要猜性别（不用「他」「她」）。
- 总长度不超过 ${MAX_CHARS} 字。只输出备忘本身：不要解释、不要标题、不要 [表情] 标签、不要代码块。
- 如果没有值得记住的新内容，原样输出现有备忘；现有备忘为空时输出「（暂无）」。`;

function readJSON(file) {
  try { return JSON.parse(fs.readFileSync(file, "utf-8")); } catch { return null; }
}

function writeAtomic(file, data) {
  const tmp = file + ".tmp";
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(tmp, data, "utf-8");
  if (fs.existsSync(file)) { try { fs.copyFileSync(file, file + ".bak"); } catch { /* ignore */ } }
  fs.renameSync(tmp, file);
}

/** 清理模型输出：去掉代码块、行首的 [表情] 标签、多余空行 */
function cleanSummary(s) {
  let t = String(s || "").replace(/```[a-z]*\n?/gi, "").replace(/```/g, "");
  t = t.split(/\r?\n/).map((l) => l.replace(/^\s*\[[^\]\n]{1,30}\]\s*/, "").trimEnd()).filter((l) => l.trim()).join("\n");
  return t.trim();
}

class LongMemory {
  constructor(dir, name = "memory.json") {
    this.dir = dir;
    this.busy = false;
    this.load(name);
  }

  /** 换一份记忆文件（切换角色时用：每个角色记得的事是分开的） */
  load(name) {
    this.file = path.join(this.dir, name);
    const d = readJSON(this.file) || readJSON(this.file + ".bak") || {};
    this.data = { summary: String(d.summary || ""), coveredUntil: Number(d.coveredUntil) || 0, updatedAt: Number(d.updatedAt) || 0 };
    this.nextTryAt = 0;
  }

  get summary() { return this.data.summary; }

  save() {
    try { writeAtomic(this.file, JSON.stringify(this.data, null, 1)); } catch (e) { console.error("保存长期记忆失败", e); }
  }

  /** 手动修改备忘 */
  set(summary) {
    this.data.summary = cleanSummary(summary).slice(0, MAX_CHARS * 2);
    this.data.updatedAt = Date.now();
    this.save();
  }

  /** 清空备忘；现有的对话都算“已整理”，不会再被整理回来 */
  clear(history = []) {
    const last = history.length ? history[history.length - 1].t || Date.now() : Date.now();
    this.data = { summary: "", coveredUntil: Math.max(last, Date.now()), updatedAt: Date.now() };
    this.save();
  }

  /** 还没整理、并且已经滑出上下文窗口的对话（windowMsgs = 0 表示不留窗口，全部算） */
  pending(history, windowMsgs) {
    const old = history.slice(0, Math.max(0, history.length - windowMsgs));
    return old.filter((m) => !m.local && m.content && (m.role === "user" || m.role === "assistant") && (m.t || 0) > this.data.coveredUntil);
  }

  /**
   * 需要的话整理一次。complete(system, userText) => Promise<string>。
   * force：不管攒没攒够、也不管在不在窗口里，把没整理过的对话全部整理。
   * 返回 "updated" | "nothing" | "busy" | "later"
   */
  async consolidate(history, windowMsgs, complete, { force = false, name } = {}) {
    if (this.busy) return "busy";
    const file = this.file; // 整理途中切换了角色的话，结果不能写进另一个角色的记忆
    if (!force && Date.now() < this.nextTryAt) return "later";
    const items = this.pending(history, force ? 0 : windowMsgs);
    if (!items.length || (!force && items.length < BATCH)) return "nothing";
    this.busy = true;
    try {
      const batch = items.slice(0, MAX_PER_RUN);
      const transcript = batch.map((m) => (m.role === "user" ? "对方：" : "我：") + String(m.content).slice(0, 600)).join("\n");
      const input = `【现有备忘】\n${this.data.summary || "（暂无）"}\n\n【较早的对话】\n${transcript}`;
      let out = cleanSummary(await complete(summarizerSystem(name), input));
      if (!out) throw new Error("整理结果为空");
      if (this.file !== file) return "nothing";
      if (/^（暂无）$/.test(out)) out = "";
      this.data.summary = out.slice(0, MAX_CHARS * 2);
      this.data.coveredUntil = batch[batch.length - 1].t || Date.now();
      this.data.updatedAt = Date.now();
      this.save();
      this.nextTryAt = 0;
      return "updated";
    } catch (e) {
      this.nextTryAt = Date.now() + RETRY_MS;
      throw e;
    } finally {
      this.busy = false;
    }
  }
}

const SUMMARIZER_SYSTEM = summarizerSystem();
module.exports = { LongMemory, cleanSummary, summarizerSystem, SUMMARIZER_SYSTEM, BATCH, MAX_CHARS };
