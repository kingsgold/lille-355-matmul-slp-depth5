"""Build new sets of helpers, and schedule them in the mirrored orientation."""
from space import *
from mirror import reverse,start,vrot,level,convert
from transview import calc
from itertools import product
from heapq import heappop,heappush
from random import Random
R=Random(488)
u,v,w=start()
a,b=reverse(w),vrot(v)
t=list(map(max,level(a),level(b)))
U=parse()[0]
r,f,name=canon(U,15)
idx={v:k for k,v in name.items()}

def helper(x,y,*more):
    m,n=idx[x],idx[y]
    for z in (m+n,abs(m-n)):
        if all(z in {idx[i]+idx[j],abs(idx[i]-idx[j])} for i,j in more):
            return z
    raise ValueError((x,y,more))
h1=helper('x8','x9',('t9','t51'))
h2=helper('t49','t51',('t25','t54'),('t29','t33'))
h3=helper('x6','t13',('t29','t15'))
h4=helper('t5','t9',('t23','t25'))
h5=helper('t24','t34',('t14','t54'),('t29','t30'))

def relations(h):
    extra=f.union(h)
    E=tris(extra)
    O=defaultdict(list)
    for i,j,k in E:
        O[i].append((k,-j))
        O[j].append((k,-i))
        O[k].append((i,j))
    return O

def build(O,pairs):
    ins=[]
    used={x:i for i,x in enumerate(r,1)}
    def add(x):
        if x<0:
            return -add(-x)
        if x not in used:
            l,h=pairs[x]
            i,j=add(l),add(h)
            ins.append([i,j])
            used[x]=len(used)+1
        return used[x]
    out=list(map(add,U))
    return dict(n=15,ops=ins,outputs=out)

def orient(h,debug=False):
    O=relations(h)
    found=set(r)
    pairs={}
    while True:
        for i in O:
            if i not in found:
                valid=[ab for ab in O[i] if all(abs(z) in found for z in ab)]
                if valid:
                    pairs[i]=valid[0]
                    found.add(i)
                    break
        else:break
    if not found>=f: return
    if debug:
        names=dict(name)
        names.update({z:'h'+str(i) for i,z in enumerate(h,1)})
        for y,ls in O.items():
            if y not in r and len(ls)>1:
                print(names[y],' '.join(('+'.join(names[abs(z)] for z in ab)) for ab in ls))
    return build(O,pairs)
if __name__=='__main__':
    p=orient([h1,h2,h3,h4,h5],True)
    print('regular',len(p['ops']),max(level(p)),'reverse',max(level(reverse(p,t),t)))
    calc(p,t)
