"""Exact binary De Groote normal form by colored vector refinement and basis individualization.
Terms are maps J -> I, K -> J, I -> K. Involutive reversal exchanges J,K and takes transposes.
"""
from collections import defaultdict,Counter
from pathlib import Path
from functools import lru_cache
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import need,parse,packed,rank

D=(3,5,5)

def transpose(x,h,w):
    return sum(((x>>(r*w+c))&1)<<(c*h+r) for r in range(h) for c in range(w))

def reverse(t):
    return [(z,transpose(y,5,5),x) for x,y,z in t]

def functions(t):
    tables=[]
    for j,(h,w) in enumerate(zip(D,D[1:]+D[:1])):
        part=[]
        for row in t:
            x=row[j] if j<2 else transpose(row[2],3,5)
            cols=[sum(((x>>(r*w+c))&1)<<r for r in range(h)) for c in range(w)]
            all_y=[0]
            for u in cols: all_y+=[v^u for v in all_y]
            part.append(all_y)
        tables.append(part)
    return tables

def linear(basis):
    table=[0]
    for x in basis:table+=[v^x for v in table]
    return table

def change(maps,bases):
    inverse=[{x:i for i,x in enumerate(linear(b))} for b in bases]
    terms=[]
    for l in range(len(maps[0])):
        data=[]
        for a in range(3):
            b=(a+1)%3; z=0
            for i,x in enumerate(bases[b]):
                y=inverse[a][maps[a][l][x]]
                for j in range(D[a]): z|=((y>>j)&1)<<(j*D[b]+i)
            data.append(z if a!=2 else transpose(z,5,3))
        terms.append(tuple(data))
    return sorted(terms)

def paint(keys):
    label={s:i for i,s in enumerate(sorted(set(keys)))}
    return [label[s] for s in keys]

def normal(t):
    maps=functions(t); calls=0
    def refine(colors,tc):
        nonlocal calls
        calls+=1;need(calls<5000,'orbit cap, do not infer nonequivalence')
        while True:
            incoming=[[[] for _ in r] for r in colors];outgoing=[[[] for _ in r] for r in colors]
            ts=[[] for _ in tc]
            for a,matrices in enumerate(maps):
                b=(a+1)%3
                for i,f in enumerate(matrices):
                    pairs=[]
                    for x,y in enumerate(f):
                        incoming[a][y].append((tc[i],colors[b][x]))
                        outgoing[b][x].append((tc[i],colors[a][y]))
                        pairs.append((colors[b][x],colors[a][y]))
                    ts[i].append(tuple(sorted(pairs)))
            nxt=[]
            for a,col in enumerate(colors):
                nxt.append(paint([(c,tuple(sorted(incoming[a][x])),tuple(sorted(outgoing[a][x])),
                                  tuple(sorted((d,col[x^y]) for y,d in enumerate(col)))) for x,c in enumerate(col)]))
            tags=paint([(v,tuple(ts[i])) for i,v in enumerate(tc)])
            if colors==nxt and tags==tc:break
            colors,tc=nxt,tags
        bases=[]
        for a,col in enumerate(colors):
            basis=[]
            for c in sorted(set(col)):
                reached=set(linear(basis));alts=[i for i,tint in enumerate(col) if tint==c and i not in reached]
                if len(alts)>1:
                    choices=[]
                    for i in alts:
                        more=[row[:] for row in colors];more[a][i]=max(col)+1
                        choices.append(refine(more,tc))
                    return min(choices)
                basis.extend(alts)
                if len(basis)==D[a]:break
            need(len(basis)==D[a],'incomplete basis');bases.append(basis)
        return change(maps,bases)
    result=refine([[0]+[1]*((1<<m)-1) for m in D],[0]*len(t))
    return result,calls

def canonical(t):
    a,n=normal(t);b,m=normal(reverse(t));return min(a,b),n+m

@lru_cache(None)
def ranks(term):
    return tuple(rank((x>>(5*i))&31 for i in range(h)) for x,h in zip(term,D[:2]+(3,)))

def invariant(t):
    r=[ranks(q) for q in t]
    return min(tuple(sorted(r)),tuple(sorted((z,y,x) for x,y,z in r)))

def test(folder):
    jobs=[folder/'lille.brent']+sorted((folder/'witnesses').glob('*_F2.brent'))
    forms={};n={};excluded={}
    pool=[tuple(map(int,s.split())) for s in (folder/'universe.txt').read_text().splitlines()]
    known=Counter()
    for row in (folder/'states.txt').read_text().splitlines():
        _,a,b=map(int,row.split());mask=(a<<64)|b
        known[invariant([x for i,x in enumerate(pool) if mask>>i&1])]+=1
    for f in jobs:
        original=packed(parse(f.read_text()));name=f.stem
        forms[name],n[name]=canonical(original)
        # Positive recovery under a nonmonomial GL transform, term permutation and axis reversal.
        base=[[1<<i for i in range(w)] for w in D]
        for x in base: x[0]^=x[-1];x.reverse()
        y=change(functions(original),base)
        need(canonical(reverse(y[::-1]))[0]==forms[name],'failed GL recovery')
        need(canonical(forms[name])[0]==forms[name],'non-idempotent representative')
        excluded[name]=known[invariant(original)]
    return dict(representatives=forms,distinct=len(set(map(tuple,forms.values()))),nodes=n,matching_rank_profiles_in_graph=excluded,positive_recoveries=len(jobs))
