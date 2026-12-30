# 检查结果的统一格式：每一条 = 名字、数值、标准、通不通过、不通过时怎么办。写到 out/<角色>/报告/，run.py 读出来显示
import json,os
class Report:
    def __init__(s,step,part): s.f=(step,part); s.L=[]
    def add(s,name,value,standard,ok,hint=''): s.L.append(dict(名=name,值=str(value),标准=standard,通过=bool(ok),办法=hint)); return bool(ok)
    def info(s,name,value): s.L.append(dict(名=name,值=str(value),标准='',通过=None,办法=''))      # 只给数字，不判断
    def save(s):
        from ctx import OUT
        os.makedirs(OUT+'报告',exist_ok=True); json.dump(s.L,open(f'{OUT}报告/{s.f[0]}__{s.f[1]}.json','w',encoding='utf8'),ensure_ascii=False,indent=1); print(f'检查 {s.f[1]}：{sum(q["通过"] is True for q in s.L)} 项通过，{sum(q["通过"] is False for q in s.L)} 项不通过')
