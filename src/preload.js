// 只暴露白名单里的 IPC，渲染进程拿不到 Node 能力
const { contextBridge, ipcRenderer } = require("electron");

const SEND = new Set([
  "pet:set-ignore", "pet:drag-move", "pet:drag-end", "pet:context-menu", "pet:scale", "pet:focus",
  "panel:open", "chat:send", "chat:abort", "pet:say-local", "pet:touch",
]);
const INVOKE = new Set([
  "cfg:get", "cfg:set", "key:set", "models:list", "history:get", "history:clear", "chat:busy", "claude:detect", "codex:detect",
  "memory:get", "memory:set", "memory:clear", "memory:consolidate",
]);
const ON = new Set([
  "pet:cursor", "pet:config", "pet:command", "panel:tab",
  "pet:touch-local", "ai:start", "ai:text", "ai:tag", "ai:done", "ai:error", "history:append", "history:cleared", "memory:updated",
]);

contextBridge.exposeInMainWorld("pet", {
  send(ch, ...args) { if (SEND.has(ch)) ipcRenderer.send(ch, ...args); },
  invoke(ch, ...args) { return INVOKE.has(ch) ? ipcRenderer.invoke(ch, ...args) : Promise.reject(new Error("blocked")); },
  on(ch, fn) {
    if (!ON.has(ch)) return () => {};
    const h = (_e, ...args) => fn(...args);
    ipcRenderer.on(ch, h);
    return () => ipcRenderer.removeListener(ch, h);
  },
});
