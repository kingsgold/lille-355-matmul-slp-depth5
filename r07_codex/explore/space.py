"""Signed sum identities in the transpose of the output circuit."""
from pathlib import Path
from itertools import combinations
from collections import defaultdict,Counter
import json

def sign(x):
    return 1 if x>0 else -1

def parse():
    rows=Path('../r06_codex/results/integer.brent').read_text().splitlines()[1:]
    return list(zip(*[[sum(int(v) << (16*j) for j,v in enumerate(t.split())) for t in row.split('|')] for row in rows]))

def units(n):
    return [1<<(16*i) for i in range(n)]

def tris(S):
    return [(x,y,x+y) for x,y in combinations(sorted(S),2) if x+y in S]

def canon(t,n):
    r=units(n)
    f=set(r)|set(map(abs,t))
    name={abs(k):'t'+str(i) for i,k in enumerate(t,1)}
    name.update({k:'x'+str(i) for i,k in enumerate(r,1)})
    return r,f,name

def close(r,E):
    avail=set(r)
    while True:
        add={k for t in E if sum(i in avail for i in t)==2 for k in t if k not in avail}
        if not add:
            return avail
        avail.update(add)

def variants(f):
    pairs=defaultdict(list)
    for a,b in combinations(sorted(f),2):
        for c in (b+a,b-a):
            if c not in f:
                pairs[c].append((a,b))
    return {z:v for z,v in pairs.items() if len(v)>=2}

if __name__=='__main__':
    for j,(t,n) in enumerate(zip(parse(),(15,25,15))):
        r,f,name=canon(t,n)
        E=tris(f)
        K=close(r,E)
        print('UVW'[j],len(f),len(E),len(K),'missing',len(f-K),*sorted(name[i] for i in f-K))
        if j!=2: continue
        for a,b,c in E:
            print(name[a],name[b],name[c],'' if c in K else '*')
        A=variants(f)
        print(Counter(len(v) for v in A.values()))
        for y,ls in A.items():
            new=close(r,E+tris(f|{y}))-K-{y}
            if len(new)>=2:
                print('new',*sorted(name[i] for i in new),'via',*(name[a]+'~'+name[b] for a,b in ls))
