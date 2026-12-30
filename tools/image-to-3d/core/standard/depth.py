# 标准体的前后厚度已经在 body.py 里，不需要校正。要校正时把整份抄到角色文件夹，填 TORSO、LEG、ARM（格式见 docs/03_素模.md）
TORSO=LEG=ARM=None
KINDS={}
def kind(n): return '身体' if n=='身体' else '衣'
def skip(o): return o.users_collection[0].name in ('头部','眼睛','口腔','头发')
def after(o,P,Y,r): return r
