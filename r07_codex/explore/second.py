from pathcheck import *
from itertools import permutations
def routes():
    ids=(1,-3,-4,5)
    assert sum(T[abs(i)-1]*sign(i) for i in ids) in (2*T[22],-2*T[22])
    z=-sum(T[abs(i)-1]*sign(i) for i in ids)//2
    for p in permutations(ids):
        if p[0]>p[-1]: continue
        prefix=z
        h=[]
        for e in p[:-1]:
            prefix+=sign(e)*T[abs(e)-1]
            h.append(abs(prefix))
        yield p,h

def probe(h,first,m):
    Q=F|set(h)
    names={**K,**{q:'h'+str(i) for i,q in enumerate(h)}}
    P=defaultdict(list)
    for x,y in combinations(sorted(Q),2):
        P[x+y].append((x,y))
        P[y-x].append((-x,y))
    for x in Q:
        P[2*x].append((x,x))
    ids=[abs(T[k-1]) for k in [2,6,m]]+[h[first]]
    offences=[]
    for coeff in product((0,1,-1,2,-2),repeat=4):
        if not any(abs(k)==1 for k in coeff) or next(k for k in coeff if k)<0:continue
        sel={x for x,k in zip(ids,coeff) if k}
        z=abs(sum(i*k for i,k in zip(ids,coeff)))
        if not z: offences.append((coeff,0))
        for x,y in P.get(z,[]):
            if 2 in map(abs,coeff) and x!=y:continue
            if sel=={abs(x),abs(y)}: continue
            if len(sel)==1:
                v,=sel
                if v==h[first] and set(h)&{abs(x),abs(y)}:continue
                if v==ids[2] and not set(h)&{abs(x),abs(y)}: continue
            offences.append((coeff,names[abs(x)],names[abs(y)]))
    return offences
if __name__=='__main__':
    for p,h in routes():
        print(p,[(i,probe(h,i,k)) for k in (24,26) for i in range(3) if probe(h,i,k)][:3])
