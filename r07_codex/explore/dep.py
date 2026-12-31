from space import *
from itertools import product
from collections import Counter
if __name__=='__main__':
    T=parse()[2]
    f=set(map(abs,T))|set(units(15))
    K=f-set(map(abs,T[:6]))
    print([sum(int(a!=0) for a in c) for c in []])
    pair={i*x+j*y:(x,y) for x in f for y in f for i,j in product([-1,1],repeat=2)}
    for length in [2,3,4,5,6]:
        cases=[]
        for idx in combinations(range(6),length):
            for signs in product([1,-1],repeat=length-1):
                comb=[T[i]*s for i,s in zip(idx,(1,*signs))]
                m=sum(comb)
                if m in pair:
                    cases.append(([s*(i+1) for s,i in zip((1,*signs),idx)],'0' if not m else [T.index(x)+1 if x in T else T.index(-x)+1 if -x in T else 'x'+str(x.bit_length()//16+1) for x in pair[m]]))
        print(length,len(cases),cases[:20])
