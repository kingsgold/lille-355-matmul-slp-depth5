"""Exact dual cuts, then codimension-one rank-one extension certificates for the exceptions."""
from itertools import product
from collections import Counter,defaultdict
from fractions import Fraction
from math import lcm
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from slices import unroll, xorall
from exterior import basis, bits, tensor
from guard import need,rank


def compress(t):
    # Changes of bases on each factor span; arbitrary replacements may be projected into these spans.
    maps=[{v:i for i,v in enumerate(unroll(basis(col)))} for col in zip(*t)]
    return [tuple(m[x] for m,x in zip(maps,row)) for row in t]

def contract(comp,a):
    b,c=(a+1)%3,(a+2)%3
    d,e,f=[max(r[i] for r in comp).bit_length() for i in (a,b,c)]
    mats=[tensor(t[b],t[c],f) for t in comp]
    L=[xorall(m for m,t in zip(mats,comp) if t[a]>>j&1) for j in range(d)]
    need(rank(L)==d,'local concise tensor')
    return L,e,f

def mat_rank(x,n,m):
    return rank((x>>(i*m))% (1<<m) for i in range(n))

def dual(L,e,f,k):
    # Numerical discovery only. Use integer scaling, then derive the exact upper cost of a column.
    from scipy.optimize import linprog
    a=range(1,1<<len(L))
    inc=[[(i&j).bit_count()%2 for i in a] for j in a]
    values=[mat_rank(x,e,f) for x in unroll(L)[1:]]
    res=linprog([-v for v in values],A_ub=inc,b_ub=[1]*len(inc),method='highs-ds')
    if not res.success: return None
    w=[max(0,Fraction(float(v)).limit_denominator(100000)) for v in res.x]
    D=lcm(*(x.denominator for x in w)); ws=[int(x*D) for x in w]
    cost=max(sum(u*v for u,v in zip(row,ws)) for row in inc)
    value=sum(u*v for u,v in zip(values,ws))
    if value>(k-1)*cost:
        return {'kind':'dual','weights':[[i,v] for i,v in enumerate(ws,1) if v],'cost':cost,'value':value}
    return None

def quotient(L,e,f):
    # Every nonzero quotient direction that could appear is represented by some rank-one matrix.
    piv={}
    def rem(v):
        for i in sorted(piv,reverse=True):
            if v>>i&1: v^=piv[i]
        return v
    for x in L:
        v=rem(x); need(v!=0,'dependent slice');piv[v.bit_length()-1]=v
    groups=defaultdict(list)
    for x,y in product(range(1,1<<e),range(1,1<<f)):
        z=tensor(x,y,f); groups[rem(z)].append(z)
    inside=groups.pop(0,[])
    h=rank(inside)
    if h==len(L): return None
    hist=Counter(rank(inside+g) for g in groups.values())
    if max(hist,default=h)>len(L): return None
    return {'kind':'quotient','inside':h,'hist':sorted(hist.items())}

def solve(labels,items):
    comp=compress([items[i] for i in labels]);k=len(comp)
    dims=[rank(col) for col in zip(*comp)]
    need(max(dims)<=k-2,'not a gap')
    modes=sorted(range(3),key=lambda a:-dims[a])
    for a in modes:
        cert=dual(*contract(comp,a),k)
        if cert: return dict(S=labels,a=a,**cert)
    for a in modes:
        if dims[a]==k-2:
            cert=quotient(*contract(comp,a))
            if cert: return dict(S=labels,a=a,**cert)
    return dict(S=labels,kind='open',dims=dims)


def solve_all(folder,items):
    gaps=sorted(tuple(map(int,r.split())) for r in (folder/'gaps.txt').read_text().splitlines())
    return [solve(row,items) for row in gaps]
