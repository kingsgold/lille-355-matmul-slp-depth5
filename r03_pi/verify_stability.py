"""Pure rational cold replay. No imports from the frame search. SLP op cost: signed binary sums only."""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations,product
from pathlib import Path
from copy import deepcopy
from math import lcm
from guard import need,parse,check


def transpose(x):return [list(c) for c in zip(*x)]
def matrix(x):return [list(x[i:i+5]) for i in range(0,len(x),5)]

def frame(path,rev,steps):
    terms=[]
    for a,b,w in parse(path.read_text())[2]:
        p,q,r=matrix(a),matrix(b),matrix(w)
        if rev:p,q,r=r,transpose(q),p
        m=[p,q,transpose(r)]
        for s,i,j,c in steps:
            need(s in [0,1,2] and i!=j and abs(c)==1,'malformed shear')
            m[s][i]=[x+c*y for x,y in zip(m[s][i],m[s][j])]
            for row in m[s-1]:row[j]-=c*row[i]
        terms.append([sum(z,[]) for z in [m[0],m[1],transpose(m[2])]])
    return terms

def scale(terms,v):
    need(all(type(t) is int and t>0 for t in v) and len(v)==3,'invalid scale')
    return [[[F(x*v[i//5]) for i,x in enumerate(a)],b,[F(x,v[i//5]) for i,x in enumerate(w)]] for a,b,w in terms]

def gamma(t):
    return [sum(sum(map(abs,a))*sum(map(abs,b))*abs(w[i]) for a,b,w in t) for i in range(15)]

def certify(case,terms):
    v=case['v'];x=scale(terms,v);z=scale(terms,case['compact'])
    K=[[[sum(abs(w[5*i+j])*sum(map(abs,b))*sum(map(abs,a[5*h:5*h+5])) for a,b,w in terms) for h in range(3)] for j in range(5)] for i in range(3)]
    need(K==case['K'],'coefficient matrix')
    g=gamma(x)
    need(max(g)==F(case['hi']) and min(max(row) for row in matrix(g))==F(case['lo']),'dual bracket')
    need(max(gamma(z))==F(case['compact_gamma']) and max(gamma(terms))==case['unscaled'],'compact')
    return x,z

def encode(t,ring):
    return 'brent-v1 3 5 5 58 '+ring+'\n'+''.join(' | '.join(' '.join(map(str,x)) for x in term)+'\n' for term in t)

def signed_slp(forms):
    # Use only coefficients 0,+1,-1. Each form is a set of signed nonzero one-based indices.
    need(all(set(f)<={-1,0,1} for f in forms),'not ternary')
    n=len(forms[0]); forms=[{(i+1)*v for i,v in enumerate(f) if v} for f in forms];ops=[]
    while True:
        pairs=Counter()
        for f in forms:
            for a,b in combinations(sorted(f,key=abs),2):pairs[(a,b) if a>0 else (-a,-b)]+=1
        if not pairs: break
        a,b=max(pairs,key=lambda p:(pairs[p],p));ops.append((a,b));t=n+len(ops)
        for f in forms:
            for s in (-1,1):
                if s*a in f and s*b in f:
                    f.remove(s*a);f.remove(s*b);f.add(s*t)
    need(all(len(f)==1 for f in forms),'empty program output')
    return dict(n=n,ops=ops,outputs=[next(iter(f)) for f in forms])

def replay(program,forms):
    n=program['n'];arr=[[int(i==j) for i in range(n)] for j in range(n)]
    def read(k):
        need(1<=abs(k)<=len(arr),'bad node');return [a if k>0 else -a for a in arr[abs(k)-1]]
    for i,j in program['ops']: arr.append([a+b for a,b in zip(read(i),read(j))])
    need([read(i) for i in program['outputs']]==forms,'SLP mismatch')

def solve(root,out,cases):
    need(len(cases)==len({(c['seed'],c['reverse']) for c in cases})==12,'channels')
    best=min(cases,key=lambda r:F(r['hi'])); compact=min(cases,key=lambda r:F(r['compact_gamma']))
    neg=[];slps={};meta={}
    def try_slp(name,t):
        if not all(set(v)<={-1,0,1} for term in t for v in term):return
        u,v,w=zip(*t);sections=[list(u),list(v),transpose(w)]
        circuits=[signed_slp(f) for f in sections]
        for pr,f in zip(circuits,sections):replay(pr,f)
        slps[name]=dict(counts=[len(pr['ops']) for pr in circuits],programs=circuits)
    for idx,c in enumerate(cases):
        path=root/c['seed'] if c['seed']=='lille.brent' else root/'witnesses'/c['seed']
        need(path.parent in (root,root/'witnesses'),'non-public input')
        raw=frame(path,c['reverse'],[]);need(c['start']==max(gamma(raw)),'initial gamma')
        t=frame(path,c['reverse'],c['steps']);x,z=certify(c,t)
        need(check(((3,5,5),'Z',t))==5625,'frame identity')
        try_slp(f'start_{idx}',raw);try_slp(f'end_{idx}',t)
        for key,scheme in [('fine',x),('compact',z)]:
            if c is (best if key=='fine' else compact):
                body=encode(scheme,'Q');need(check(parse(body))==5625,'witness')
                (out/(key+'.brent.txt')).write_text(body)
                meta[key]=dict(case=idx,den=lcm(*(F(a).denominator for term in scheme for vec in term for a in vec)),gamma=str(max(gamma(scheme))))
        if c is best:
            for which in ['hi','lo','K']:
                altered=deepcopy(c)
                if which=='K':altered['K'][0][0][0]+=1
                else:altered[which]=str(F(c[which])+1)
                try: certify(altered,t)
                except ValueError:neg.append(which)
                else:raise ValueError('certificate mutation passed')
    need(len(neg)==3,'control count')
    win=min(slps,key=lambda k:sum(slps[k]['counts']))
    idx=int(win.split('_')[-1]);c=cases[idx]
    path=root/c['seed'] if c['seed']=='lille.brent' else root/'witnesses'/c['seed']
    t=frame(path,c['reverse'],[] if win.startswith('start') else c['steps'])
    (out/'slp.brent.txt').write_text(encode(t,'Z'))
    return dict(witnesses=meta,slp=win,slp_gamma=max(gamma(t)),program=slps[win],counts={k:sum(v['counts']) for k,v in slps.items()},controls=neg)
