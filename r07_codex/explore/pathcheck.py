from space import *
from itertools import product
T=parse()[2]
F=set(map(abs,T))|set(units(15))
K={k:('x'+str(k.bit_length()//16+1) if k in units(15) else 'w'+str(next(i+1 for i,q in enumerate(T) if abs(q)==k))) for k in F}
def pairs():
    d=defaultdict(list)
    for x,y in combinations(sorted(F),2):
        d[x+y].append((x,y))
        d[y-x].append((-x,y))
    for x in F:
        d[2*x].append((x,x))
    return d
def show(x):
    return ('-' if x<0 else '')+K[abs(x)]
def test(h):
    P=pairs()
    idx=list(range(1,7))+[h]
    for sz in range(1,len(idx)+1):
        L=[]
        for subset in combinations(idx,sz):
            if h not in subset and h>0: continue
            for signs in product([1,-1],repeat=sz-1):
                ids=[i*s for i,s in zip(subset,(1,*signs))]
                z=sum(sign(i)*T[abs(i)-1] for i in ids)
                if z==0: L.append((ids,0))
                for x,y in P.get(abs(z),[]):
                    if {abs(x),abs(y)}==set(abs(T[i-1]) for i in subset): continue
                    L.append((ids,(show(x),show(y))))
        print(sz,len(L),L[:20])
if __name__=='__main__':
    for h in (24,26):test(h)
