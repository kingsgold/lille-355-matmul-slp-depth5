"""Read the shared sums and delays of the preceding schedule."""
import json
from collections import Counter
from pathlib import Path

def show(p,arrival):
    m=p['n']
    graph = {k:op for k,op in enumerate(p['ops'],m+1)}
    use=Counter(abs(q) for op in [*graph.values(),p['outputs']] for q in op)
    d=[0]*(m+1)
    v=[0]+arrival
    for a,b in graph.values():
        d.append(1+max(d[abs(a)],d[abs(b)]))
        v.append(1+max(v[abs(a)],v[abs(b)]))
    def terms(id,recursive=False):
        if abs(id)<=m or (use[abs(id)]>1 and not recursive):
            return [id]
        a,b=graph[abs(id)]
        s=1 if id>0 else -1
        return terms(a*s)+terms(b*s)
    for i in graph:
        if use[i]>1 or i in map(abs,p['outputs']):
            t=terms(i,True)
            if m!=58 and v[i]<4: continue
            print('%3d x%d layer%d d%d %3d'%(i,use[i],d[i],v[i],sum(2**v[abs(x)] for x in t)),' '.join('%d(%d)'%(x,v[abs(x)]) for x in t))
    return [v[abs(q)] for q in p['outputs']]

if __name__=='__main__':
    u,v,w=json.loads(Path('../r06_codex/results/integer.json').read_text())['programs']
    a,b=show(u,[0]*15),show(v,[0]*25)
    show(w,list(map(max,a,b)))
