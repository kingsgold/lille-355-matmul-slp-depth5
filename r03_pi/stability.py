"""Colab only. Fixed 355 output. Search integral shears, certify positive row scaling of winner."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import sys
import numpy as np
from guard import parse, need, check


def load(p,rev):
    raw=parse(p.read_text())[2]
    a,b,w=[np.array(rows,dtype=np.int64).reshape(58,-1,5) for rows in zip(*raw)]
    if rev:a,b,w=w,b.transpose(0,2,1),a
    return [a,b,w.transpose(0,2,1)]

def shear(rows,code):
    s,i,j,q=code
    r=(s-1)%3
    new=rows.copy();new[s]=rows[s].copy();new[r]=rows[r].copy()
    new[s][:,i,:]+=q*rows[s][:,j,:]
    new[r][:,:,j]-=q*rows[r][:,:,i]
    return new

def kernel(rows):
    a,b,c=map(np.abs,rows)
    return np.einsum('tji,t,th->ijh',c,b.sum((1,2)),a.sum(2))

def policy(k):
    # Double precision guides integer search only. No floating point used to certify any endpoints.
    v=np.ones(3)
    for _ in range(95):
        y=(k@v).max(axis=1)
        if max(y/v)-min(y/v)<1e-12:break
        v=y/y[0]
    t=(k@v).argmax(axis=1)
    return max((k@v).max(axis=1)/v),list(map(int,t))

def bound(K):
    # For each row fix a maximizing output coordinate and power-iterate that rational matrix.
    _,p=policy(K)
    M=[[int(x) for x in K[i,j]] for i,j in enumerate(p)]
    v=[1]*3
    for _ in range(360):
        y=[sum(a*b for a,b in zip(row,v)) for row in M]
        v=[10**15]+[(z*10**15+y[0]//2)//y[0] for z in y[1:]]
    def value(x):
        return [[F(sum(int(a)*b for a,b in zip(row,x)),x[i]) for row in K[i]] for i in range(3)]
    g=value(v); low=min(max(row) for row in g);high=max(map(max,g))
    # Small positive integer row ratios for a separate compact solution.
    points=set()
    for m in range(1,33):
        for u,w in product((0,1),repeat=2):points.add((m,m*v[1]//v[0]+u,m*v[2]//v[0]+w))
    small=min((max(map(max,value(x))),max(x),x) for x in points if min(x)>0 and max(x)<=64)
    return {'K':K.tolist(),'v':v,'lo':str(low),'hi':str(high),'compact':list(small[2]),'compact_gamma':str(small[0])}

def vertices(folder):
    return [folder/'lille.brent']+sorted((folder/'witnesses').glob('*_Z.brent'))

def solve(folder):
    moves=[(a,i,j,q) for a,n in enumerate([3,5,5]) for i,j in product(range(n),repeat=2) if i!=j for q in [-1,1]]
    records=[]
    for path in vertices(folder):
        for rev in [False,True]:
            rows=load(path,rev);K=kernel(rows)
            history=[];start=int(K.sum(2).max()); nnz=sum(np.count_nonzero(r) for r in rows)
            def score(data):
                k=kernel(data)
                return (round(policy(k)[0],8),int(k.sum(2).max()),sum(int(np.count_nonzero(a)) for a in data))
            curr=score(rows)
            for _ in range(8):
                best,action=min((score(shear(rows,m)),m) for m in moves)
                if best>=curr: break
                curr=best;rows=shear(rows,action);history.append(action)
            need(max(int(abs(a).max()) for a in rows)<512,'unexpected coefficient')
            rec=dict(seed=path.name,reverse=rev,start=start,steps=history,unscaled=curr[1],nnz=curr[2],start_nnz=int(nnz))
            rec.update(bound(kernel(rows)));records.append(rec)
    return records
