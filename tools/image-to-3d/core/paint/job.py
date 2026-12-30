# 跑一个贴图脚本。python core/paint/job.py --char 名字 --job face   （要用 Blender 的：blender -b --python core/paint/job.py -- --char 名字 --job bangs）
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import ctx,importlib,importlib.util
n=ctx._arg('--job'); t=time.time(); os.makedirs(ctx.OUT+'textures',exist_ok=True); os.makedirs(ctx.WORK,exist_ok=True); m=f'characters.{ctx.NAME}.prep'; k=f'{m}.{n}' if importlib.util.find_spec(m) and importlib.util.find_spec(f'{m}.{n}') else f'paint.{n}'
q=importlib.import_module(k); q.main() if hasattr(q,'main') else None; print(f'贴图 {n} 完成，{time.time()-t:.1f} 秒')
