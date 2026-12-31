"""Refine the best diagonal frame. Decimal Newton is discovery only; dual remains rational."""
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
from pathlib import Path
import json
from stability import load
from diagonal import exponents,certify
from guard import need

def eliminate(a):
    n=len(a)
    for i in range(n):
        j=max(range(i,n),key=lambda j:abs(a[j][i]));a[i],a[j]=a[j],a[i]
        p=a[i][i];need(abs(p)>D('1e-45'),'singular KKT')
        a[i]=[v/p for v in a[i]]
        for j in range(n):
            if i!=j and a[j][i]:a[j]=[x-y*a[j][i] for x,y in zip(a[j],a[i])]
    return [row[-1] for row in a]

def newton(x,lin,keys,counts):
    n=len(lin);d=10
    values=[D(0)]*n;grads=[[D(0)]*d for _ in range(n)];hess=[[D(0)]*d for _ in range(d)]
    for e,row in zip(keys,counts):
        nz=[(j,v) for j,v in enumerate(e) if v]
        u=D(1)
        for j,v in nz:u*=x[j]**v
        mass=D(0)
        for a,c in enumerate(row):
            if c:
                m=u*c;mass+=lin[a]*m;values[a]+=m
                for j,v in nz:grads[a][j]+=v*m
        for j,v in nz:
            for k,w in nz:hess[j][k]+=mass*v*w
    A=[]
    for i in range(d):
        g=[row[i] for row in grads]
        A.append(hess[i]+g+[-sum(l*s for l,s in zip(lin,g))])
    for j in range(1,n):
        A.append([a-b for a,b in zip(grads[j],grads[0])]+[D(0)]*n+[values[0]-values[j]])
    A.append([D(0)]*d+[D(1)]*n+[D(1)-sum(lin)])
    step=eliminate(A)
    return [v*(1+u) for v,u in zip(x,step)],[v+u for v,u in zip(lin,step[d:])]

def run(root,out):
    s=json.loads((root/'initial.json').read_text());text=load(root/'lille.brent',False)
    keys,table=exponents(text);use=[i for i,v in enumerate(s['mix']) if v]
    with localcontext() as cx:
        cx.prec=68
        x=[D(v)/10**11 for v in s['v']];lin=[D(s['mix'][i])/sum(s['mix']) for i in use]
        for _ in range(5):x,lin=newton(x,lin,keys,table[use].T.tolist())
        need(min(x+lin)>0,'boundary optimum')
        v=[round(u*10**16) for u in x];mix=[0]*15
        for i,y in zip(use,lin):mix[i]=round(y*10**20)
    cert=certify(keys,table,[F(y,10**5) for y in v],mix)
    cert.update(v=v,unit=10**16)
    (out/'tight.json').write_text(json.dumps(cert)+'\n')
