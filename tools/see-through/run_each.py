"""放到 See-through 仓库根目录下使用（https://github.com/shitagaki-lab/see-through）。

逐张抠层：workspace/batch_input 里每张图单独起一个进程跑 inference_psd.py，每张限时。
一张卡住（显存溢出到共享内存时会慢几十倍，跑之前先关掉游戏等占显存的程序）不会拖住后面的，跑完的那张立刻有结果。
用法（任意 Python 都行，真正干活的是 .venv 里的 Python）：
    python run_each.py [每张限时分钟，默认 30]
日志：workspace/batch_each.log；结果：workspace/layerdiff_output/<名字>.psd
"""
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
INPUT = HERE / "workspace" / "batch_input"
OUT = HERE / "workspace" / "layerdiff_output"
LOG = HERE / "workspace" / "batch_each.log"
PY = HERE / ".venv" / "Scripts" / "python.exe"
LIMIT = float(sys.argv[1]) * 60 if len(sys.argv) > 1 else 30 * 60

env = dict(os.environ, HF_HOME=str(HERE / ".hf-home"), HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
           PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")


def note(msg: str) -> None:
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


imgs = sorted(p for p in INPUT.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
note(f"开始：{len(imgs)} 张，每张限时 {LIMIT / 60:.0f} 分钟")
for img in imgs:
    if (OUT / f"{img.stem}.psd").exists():
        note(f"{img.stem}：已经有结果，跳过")
        continue
    t0 = time.time()
    note(f"{img.stem}：开始")
    with open(HERE / "workspace" / f"run_{img.stem}.log", "w", encoding="utf-8") as lf:
        p = subprocess.Popen([str(PY), "inference/scripts/inference_psd.py", "--srcp", str(img), "--save_to_psd",
                              "--group_offload"], cwd=HERE, env=env, stdout=lf, stderr=subprocess.STDOUT)
        try:
            code = p.wait(timeout=LIMIT)
            ok = code == 0 and (OUT / f"{img.stem}.psd").exists()
            note(f"{img.stem}：{'完成' if ok else f'失败（退出码 {code}）'}，用时 {(time.time() - t0) / 60:.1f} 分钟")
        except subprocess.TimeoutExpired:
            # .venv 的 python.exe 是个启动器，真正的进程是它的子进程：整棵进程树一起结束
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
            note(f"{img.stem}：超时（{LIMIT / 60:.0f} 分钟），已结束，接着跑下一张")
note("全部结束")
