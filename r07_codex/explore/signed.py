from pathcheck import *
def test2(idx):
    P=pairs()
    for sz in range(1,len(idx)+1):
        L=[]
        for subset in combinations(idx,sz):
            for signs in product([1,-1,2,-2],repeat=sz):
                if signs[0]<0 or all(abs(k)==2 for k in signs): continue
                ids=list(zip(subset,signs))
                z=sum(s*T[i-1] for i,s in ids)
                if z==0: L.append((ids,0))
                for x,y in P.get(abs(z),[]):
                    if 2 in map(abs,signs) and x!=y: continue
                    if {abs(x),abs(y)}==set(abs(T[i-1]) for i in subset): continue
                    L.append((ids,(show(x),show(y))))
        print(sz,len(L),L[:8])
if __name__=='__main__':
    for h in (24,26):test2([1,2,3,4,5,6,h])
