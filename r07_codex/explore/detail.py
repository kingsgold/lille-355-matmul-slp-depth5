from pathlib import Path
import json
from collections import Counter
p=json.loads(Path('../r06_codex/results/integer.json').read_text())['programs']
for program in p[:2]:
    n=program['n']
    outs=program['outputs']
    uses=Counter(abs(i) for pair in program['ops'] for i in pair)
    d=[0]*(n+1)
    x=[0]+[Counter({i:1}) for i in range(1,n+1)]
    for k,(a,b) in enumerate(program['ops'],n+1):
        d.append(1+max(d[abs(a)],d[abs(b)]))
        v=Counter()
        for j in [a,b]:
            for i,c in x[abs(j)].items():
                v[i]+=c*(1 if j>0 else -1)
        x.append(v)
        print('%2d = %3d %3d | d%d uses%d m%-5s'%(k,a,b,d[k],uses[k],','.join(str(i) for i,t in enumerate(outs,1) if abs(t)==k)),' '.join(('%+d'%(i*q)) for i,q in sorted(v.items()) if q))
