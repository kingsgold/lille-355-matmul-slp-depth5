"""Colab mathematical worker: fixed-frame minimax with three diagonal groups.
Numerical optimization locates candidates; only the rational verifier can certify a bound.
"""
import json,sys
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction as Q
from itertools import product
from math import lcm
import numpy as np
from scipy.optimize import minimize,linprog
from stability import load,shear
from guard import need


def exponents(t):
    a,b,c=t
    table=defaultdict(Counter)
    def code(i,j,k,l,u,v):
        return tuple(int(i==r)-int(u==r) for r in range(1,3))+tuple(int(k==r)-int(j==r) for r in range(1,5))+tuple(int(v==r)-int(l==r) for r in range(1,5))
    for x,y,z in zip(a,b,c):
        for (i,j),(k,l),(v,u) in product(zip(*np.nonzero(x)),zip(*np.nonzero(y)),zip(*np.nonzero(z))):
            table[code(i,j,k,l,u,v)][int(5*u+v)]+=abs(int(x[i,j]*y[k,l]*z[v,u]))
    keys=sorted(table)
    counts=np.array([[table[e][o] for e in keys] for o in range(15)],dtype=np.int64)
    return keys,counts


def locate(keys,counts):
    e=np.asarray(keys,dtype=float);c=counts.astype(float)
    def evaluate(x):
        vals=np.exp(e@x[:-1]);return c@vals,(c*vals)@e
    def fun(x):return x[-1]-evaluate(x)[0]/100
    def deriv(x):return np.c_[-evaluate(x)[1]/100,np.ones(15)]
    init=np.zeros(11); init[-1]=max(c.sum(1))/100
    r=minimize(lambda x:x[-1],init,jac=lambda x:np.eye(11)[10],bounds=[(-6,6)]*10+[(0,256)],method='SLSQP',constraints={'type':'ineq','fun':fun,'jac':deriv},options={'ftol':1e-13,'maxiter':320})
    x=r.x;g,grad=evaluate(x)
    # KKT multipliers from a minimax tolerance fit. Restrict to nearly active rows.
    active=np.flatnonzero(g>max(g)-1e-6)
    G=grad[active].T
    q=linprog([0.]*len(active)+[1.],A_ub=np.c_[np.vstack([G,-G]),-np.ones(20)],b_ub=np.zeros(20),A_eq=[([1.]*len(active)+[0.])],b_eq=[1.],method='highs')
    need(q.success,'multiplier fit')
    lam=np.zeros(15)
    lam[active]=q.x[:-1]
    return np.exp(x[:-1]),lam


def vector(x):
    return [max(1,round(float(v)*10**11)) for v in x]


def exact_solve(cols,target):
    # Independent columns, possibly fewer than ten if the active objective is flat along a ray.
    n=len(cols);data=[[Q(c[i]) for c in cols]+[target[i]] for i in range(10)]
    for j in range(n):
        h=next(i for i in range(j,10) if data[i][j]);data[h],data[j]=data[j],data[h]
        data[j]=[v/data[j][j] for v in data[j]]
        for i in range(10):
            if i==j or not data[i][j]:continue
            data[i]=[p-data[i][j]*q for p,q in zip(data[i],data[j])]
    need(all(not r[-1] for r in data[n:]),'inconsistent balancing equations')
    return [data[i][-1] for i in range(n)]


def mass(keys,counts,v,mix):
    def weight(e):
        w=Q(1)
        for x,p in zip(v,e):
            if p:w*=Q(x,10**11)**p
        return w
    raw=[]
    for j,e in enumerate(keys):
        total=sum(int(c)*m for c,m in zip(counts[:,j],mix))
        raw.append(weight(e)*Q(total,sum(mix)) if total else Q(0))
    return raw


def certify(keys,counts,v,mix):
    raw=mass(keys,counts,v,mix)
    rhs=[-sum(m*e[i] for m,e in zip(raw,keys) if e[i]) for i in range(10)]
    # Get a nonnegative cone representation of -gradient with small relative overshoot.
    use=[j for j,m in enumerate(raw) if m and any(keys[j])]
    s=max(map(abs,rhs))
    adjust={}
    if s:
        r=linprog([1/max(1e-6,float(raw[j])) for j in use],A_eq=np.array([keys[j] for j in use]).T,b_eq=[float(x/s) for x in rhs],method='highs-ds')
        selected=[use[i] for i,v0 in enumerate(r.x) if v0>1e-9] if r.success else []
        # Complete an independent set for exact rational cleanup; do not accept a float residual.
        span=[];ind=[]
        for j in selected+sorted(use,key=lambda j:-raw[j]):
            if len(span)==10:break
            if np.linalg.matrix_rank(np.array(span+[keys[j]],dtype=float))>len(span):
                span.append(keys[j]);ind.append(j)
        corrected=exact_solve(span,rhs)
        adjust=dict(zip(ind,corrected))
    factor=Q(1)
    for j,d in adjust.items():
        need(raw[j]+d>=0,'negative mass')
        if d>0: factor=min(factor,raw[j]/(raw[j]+d))
    bound=factor*(sum(raw)+sum(adjust.values()))
    return dict(v=v,mix=mix,adjust=[[list(keys[i]),str(delta)] for i,delta in adjust.items() if delta],factor=str(factor),lower=str(bound))


def run(folder,frames):
    results=[]
    for i,r in enumerate(frames):
        data=load(folder/r['seed'] if r['seed']=='lille.brent' else folder/'witnesses'/r['seed'],r['reverse'])
        for op in r['steps']: data=shear(data,op)
        keys,c=exponents(data);x,m=locate(keys,c)
        v=vector(x);mix=[max(0,int(round(z*10**10))) for z in m]
        cert=certify(keys,c,v,mix)
        g=max(np.asarray(c)@np.exp(np.asarray(keys)@np.log(x)))
        # Separate rational with small numerator and denominator for implementation.
        options=[]
        for limit in (2,3,4,5,6,8,10,12,16,20,24,30,40,50,64):
            point=[Q(float(v0)).limit_denominator(limit) for v0 in x]
            if min(point)<=0:continue
            value=max(c@np.exp(np.array(keys)@np.log(list(map(float,point)))))
            options.append((float(value),limit,point))
        need(options,'compact scales');short=min(options)[2]
        cert.update(index=i,compact=list(map(str,short)))
        results.append(cert)
        print('frame',i,'suggested',round(float(g),6),'bracket lower',round(float(Q(cert['lower'])),6),flush=True)
    return results
