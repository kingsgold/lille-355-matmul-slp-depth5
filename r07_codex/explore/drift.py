"""Analyze exact two-term shears, after consolidating primitive directions."""
from fractions import Fraction as F
from pathlib import Path
from itertools import permutations
from math import gcd

def load(d):
    key='D'+str(d) if d>1 else 'integer'
    path=Path('../r04_codex/results' if d>1 else '../r06_codex/results')/(key+'.brent')
    return [[tuple(int(F(x)*d) for x in t.split()) for t in r.split('|')] for r in path.read_text().splitlines()[1:]]
def prim(t):
    s=1
    p=[]
    for x in t:
        k=gcd(*x)*(1 if next(z for z in x if z)>0 else -1)
        s*=k
        p.append(tuple(v//k for v in x))
    return s,p
def norm(t):
    u,v,w=t
    h=sum(map(abs,u))*sum(map(abs,v))
    return tuple(h*abs(z) for z in w)
def combine(x,y,a,b):
    return tuple(a*k+b*m for k,m in zip(x,y))
def options(t):
    reduced=list(map(prim,t))
    for a in range(3):
        b,c=(a+1)%3,(a+2)%3
        for i,j in permutations(range(58),2):
            g,x=reduced[i]
            h,y=reduced[j]
            if x[a]!=y[a]: continue
            base=combine(norm(t[i]),norm(t[j]),1,1)
            for u in (-1,1):
                r,s=x.copy(),y.copy()
                r[b]=combine(x[b],y[b],g,u)
                s[c]=combine(y[c],x[c],h,-u)
                q=combine(combine(norm(r),norm(s),1,1),base,1,-1)
                yield (a,i+1,j+1,u),q
if __name__=='__main__':
    for d in (1,2,6):
        t=load(d)
        amps=[sum(x) for x in zip(*map(norm,t))]
        print(d,*amps)
        for op,q in options(t):
            if min(q)<0:
                print(op,'lowers',[(i,k) for i,k in enumerate(q,1) if k<0],'peak',str(F(max(combine(amps,q,1,1)),d**3)))
