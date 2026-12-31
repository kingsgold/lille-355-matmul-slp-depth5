"""Local reassociation on the output circuit, in original r06 register numbers."""
from pathlib import Path
from collections import Counter
from heapq import heappush,heappop
import json

BASE=Path('../r06_codex/results/integer')
def level(p,d=None):
    t=[0]+([0]*p['n'] if d is None else d)
    for a,b in p['ops']:
        t.append(1+max(t[abs(a)],t[abs(b)]))
    return [t[abs(q)] for q in p['outputs']]

def simplify(p,edits,t,cap,latency):
    n=p['n']
    defs={k:op for k,op in enumerate(p['ops'],n+1)}
    defs.update(edits)
    use=Counter(abs(x) for row in defs.values() for x in row)
    use.update(abs(x) for x in p['outputs'])
    # Unfold only the single-use links. Sort binary trees by arrival time.
    regs={k:k for k in range(1,n+1)}
    ops=[]
    dep=[0]+[max(i,latency-cap) for i in t]
    def leaves(x):
        if abs(x) in regs:
            yield regs[abs(x)]*(1 if x>0 else -1)
        else:
            for i in defs[abs(x)]:
                yield from leaves(i if x>0 else -i)
    for k,op in defs.items():
        if use[k]<2 and k not in p['outputs']:
            continue
        h=[]
        for val in op:
            for x in leaves(val):
                heappush(h,(dep[abs(x)],x))
        while len(h)>1:
            _,a=heappop(h)
            bdep,b=heappop(h)
            ops.append([a,b])
            dep.append(bdep+1)
            heappush(h,(dep[-1],len(dep)-1))
        regs[k]=h[0][1]
    return dict(n=n,ops=ops,outputs=[regs[x] for x in p['outputs']])

def write(pp,name):
    obj=dict(programs=pp,counts=[len(p['ops']) for p in pp])
    Path(name+'.json').write_text(json.dumps(obj)+'\n')
    Path(name+'.brent').write_bytes(BASE.with_suffix('.brent').read_bytes())

def start():
    return json.loads(BASE.with_suffix('.json').read_text())['programs']

if __name__=='__main__':
    u,v,w=start()
    arr=list(map(max,level(u),level(v)))
    # Move the register 94 contribution from both 97 and 98 to outputs 7,9.
    edits={95:[-75],98:[-44],128:[71,127,94],132:[-83,97,94]}
    for height,span in [(5,9),(5,8),(6,8)]:
        out=simplify(w,edits,arr,height,span)
        print(len(out['ops']),level(out),level(out,arr))
        write([u,v,out],f'runs/pivot{height}_{span}')
