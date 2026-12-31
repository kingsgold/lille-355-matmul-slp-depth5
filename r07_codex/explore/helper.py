from space import *
def helpers(j):
    t=parse()[j]
    r,f,name=canon(t,[15,25,15][j])
    E=tris(f)
    K=close(r,E)
    A=variants(f)
    def describe(ls):
        return ' '.join(('%s~%s'%(name[a],name[b])) for a,b in ls)
    print('outside',*[name[k] for k in f-K])
    for tri in E:
        if any(k not in K for k in tri):
            print('dep',*[name[q] for q in tri])
    for y,ls in A.items():
        T=close(r,E+[(a,b,y) for a,b in ls])
        new=T-K-{y}
        if new:
            print('new',*sorted(name[i] for i in new),'via',describe(ls))
    return r,f,name,E,K,A
if __name__=='__main__':
    helpers(0)
    helpers(1)
