"""Independent integer circuits and exact Brent coefficient checks. No synthesis imports."""
import json
from fractions import Fraction
from math import lcm
from pathlib import Path
import re
import sys

def need(condition, reason):
    if not condition:
        raise ValueError(reason)

def decode(data, D):
    head,*rows = data.splitlines()
    need(head == 'brent-v1 3 5 5 58 '+('Z' if D==1 else 'Q'), 'header')
    need(len(rows)==58,'rank')
    terms=[]
    d=1
    for row in rows:
        fields=row.split('|')
        need(len(fields)==3,'arity')
        triple=[]
        for word,size in zip(fields,(15,25,15)):
            coeffs=word.split()
            need(len(coeffs)==size,'width')
            need(all(re.fullmatch(r'-?(0|[1-9]\d*)(/[1-9]\d*)?' if D>1 else r'-?(0|[1-9]\d*)', c) for c in coeffs),'coefficient')
            v=tuple(map(Fraction,coeffs))
            need(any(v),'zero factor')
            d=lcm(d,*(x.denominator for x in v))
            triple.append(v)
        terms.append(triple)
    need(d==D,'denominator')
    return terms

def contract(terms,D):
    # Dense tensor after clearing a common denominator separately on each factor.
    plane=[[[0]*15 for b in range(25)] for a in range(15)]
    amp=[0]*15
    totals=[0]*15
    for term in terms:
        a,b,c=[[(i,int(x*D)) for i,x in enumerate(v) if x] for v in term]
        for k,z in c:
            totals[k]+=sum(abs(x) for _,x in a)*sum(abs(y) for _,y in b)*abs(z)
            for i,x in a:
                for j,y in b:
                    t=x*y*z
                    plane[i][j][k]+=t
                    amp[k]+=abs(t)
    n=0
    for i,rows in enumerate(plane):
        for j,line in enumerate(rows):
            for k,v in enumerate(line):
                target=i//5==k//5 and i%5==j//5 and j%5==k%5
                need(v==int(target)*D**3,'Brent')
                n+=1
    need(amp==totals and n==5625,'amplification')
    out=[str(Fraction(v,D**3)) for v in amp]
    return dict(products=len(terms),coefficients=n,D=D,gamma=str(Fraction(max(amp),D**3)),amplification=out)

def stage(p,n,targets,arrival):
    need(type(p)==dict and set(p)=={'ops','outputs','n'} and type(p['n'])==int and p['n']==n,'program')
    need(type(p['outputs'])==list and len(p['outputs'])==len(targets),'outputs')
    need(type(p['ops'])==list,'instructions')
    reg=[None]+[tuple(int(i==j) for j in range(n)) for i in range(n)]
    d=[0]*(n+1)
    t=[0]+list(arrival)
    def get(x):
        need(type(x)==int and 0<abs(x)<len(reg),'reference')
        return reg[x] if x>0 else tuple(-v for v in reg[-x])
    for op in p['ops']:
        need(type(op)==list and len(op)==2,'binary')
        u,v=map(get,op)
        a,b=map(abs,op)
        reg.append(tuple(x+y for x,y in zip(u,v)))
        d.append(max(d[a],d[b])+1)
        t.append(max(t[a],t[b])+1)
    need(list(map(get,p['outputs']))==targets,'linear map')
    # Compute distinct backward distances too. A dead gate has no output path.
    tail=[-1]*len(reg)
    for x in p['outputs']:
        tail[abs(x)]=0
    for k in range(len(reg)-1,n,-1):
        need(tail[k]>=0,'unused')
        for x in p['ops'][k-n-1]:
            tail[abs(x)]=max(tail[abs(x)],tail[k]+1)
    end=[t[abs(k)] for k in p['outputs']]
    need(max(d)==max(tail[1:n+1]),'layer depth')
    need(max(end)==max(a+b for a,b in zip(arrival,tail[1:n+1]) if b>=0),'path depth')
    return max(d),end,[d[abs(k)] for k in p["outputs"]]

def circuit(terms,doc):
    need(type(doc)==dict and set(doc)=={'programs','counts'},'schema')
    pp=doc['programs']
    need(type(pp)==list and len(pp)==3,'stages')
    bill=[len(p['ops']) for p in pp]
    need(bill==doc['counts'] and all(type(k)==int for k in doc['counts']),'billing')
    a,b,c=zip(*terms)
    du,tu,lu=stage(pp[0],15,list(a),[0]*15)
    dv,tv,lv=stage(pp[1],25,list(b),[0]*25)
    dw,tw,lw=stage(pp[2],58,list(zip(*c)),list(map(max,tu,tv)))
    return dict(counts=bill,additions=sum(bill),depths=[du,dv,dw],max_layer=max(du,dv,dw),
                full_path_additions=max(tw),output_arrivals=tw,output_layer_depths=lw,reverse_depth_checked=True)

def read_doc(path):
    def unique(pairs):
        need(len(dict(pairs))==len(pairs),'duplicate keys')
        return dict(pairs)
    return json.loads(Path(path).read_text(),object_pairs_hook=unique)

def measure(path,D=1):
    stem=Path(path)
    terms=decode(stem.with_suffix('.brent').read_text('ascii'),D)
    result=contract(terms,D)
    if D==1:
        result.update(circuit(terms,read_doc(stem.with_suffix('.json'))))
    return result

if __name__=='__main__':
    for name in sys.argv[1:]:
        d={'D2':2,'D6':6}.get(Path(name).stem,1)
        print(name,measure(name,d))
