from space import *
from itertools import combinations
def show(j):
    t=parse()[j]
    r,f,name=canon(t,[15,25,15][j])
    E=tris(f)
    K=close(r,E)
    A=variants(f)
    for y in sorted(f-K,key=lambda y:name[y]):
        print(name[y],end=' ')
        options=set()
        for v,ls in A.items():
            for a,b in ls:
                if y in (a,b):
                    for c,d in ls:
                        if y not in (c,d):
                            other=a if y==b else b
                            row=tuple(sorted(name[k] for k in (other,c,d)))
                            options.add(row)
        print(len(options),' '.join(','.join(row) for row in sorted(options)))
if __name__=='__main__':
    show(2)
    show(0)
    show(1)
