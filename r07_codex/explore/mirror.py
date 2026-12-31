"""Interchange input and output roles, explicitly transposing both circuits."""
from pivot import start,level,write,BASE
from heapq import heappush,heappop
from pathlib import Path
import json

def reverse(p,arrival=None):
    n=p['n']
    m=len(p['outputs'])
    fans=[[] for x in range(n+1+len(p['ops']))]
    depth=[0]+([0]*m if arrival is None else arrival)
    ops=[]
    def send(k,i):
        heappush(fans[abs(k)],(depth[abs(i)],i if k>0 else -i))
    for i,k in enumerate(p['outputs'],1):
        send(k,i)
    def add(h):
        while len(h)>1:
            _,a=heappop(h)
            d,b=heappop(h)
            ops.append([a,b])
            depth.append(d+1)
            heappush(h,(d+1,len(depth)-1))
        return h[0][1]
    for k in range(len(fans)-1,n,-1):
        v=add(fans[k])
        for src in p['ops'][k-n-1]:
            send(src,v)
    return dict(n=m,ops=ops,outputs=[add(h) for h in fans[1:n+1]])

def rotate(x):
    return x if abs(x)>25 else (1 if x>0 else -1)*(1+(abs(x)-1)//5+5*((abs(x)-1)%5))
def vrot(p):
    return dict(n=25,ops=[[rotate(a),rotate(b)] for a,b in p['ops']],outputs=list(map(rotate,p['outputs'])))
def convert(path):
    rows=BASE.with_suffix('.brent').read_text().splitlines()
    ans=[rows[0]]
    for r in rows[1:]:
        u,v,w=[t.strip() for t in r.split('|')]
        ans.append(' | '.join([w,' '.join(v.split()[rotate(i)-1] for i in range(1,26)),u]))
    Path(path+'.brent').write_text('\n'.join(ans)+'\n')

if __name__=='__main__':
    for tag in ['../r06_codex/results/integer','runs/pivot5_9','../r05_codex/results/integer']:
        u,v,w=json.loads(Path(tag+'.json').read_text())['programs']
        a,b=reverse(w),vrot(v)
        t=list(map(max,level(a),level(b)))
        print(tag,'U,V depths',max(level(a)),max(level(b)),'cost',len(a['ops']),len(b['ops']))
        for k in (0,3,4,5):
            c=reverse(u,[max(k,x) for x in t])
            print(k,max(level(c)),max(level(c,t)),level(c,t))
        if tag.startswith('runs'):
            name='runs/mirror'
            write([a,b,c],name)
            convert(name)
