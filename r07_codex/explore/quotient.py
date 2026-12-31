"""Small GF(2) distance tests for budgets of auxiliary additions."""
from pathlib import Path
from itertools import combinations
from collections import deque

def read():
    return [sum((int(q)%2)<<i for i,q in enumerate(row.split('|')[2].split())) for row in Path('../r06_codex/results/integer.brent').read_text().splitlines()[1:]]

def metric(gen):
    dist={0:0}
    q=deque([0])
    while q:
        x=q.popleft()
        for t in gen:
            y=x^t
            if y not in dist:
                dist[y]=dist[x]+1
                q.append(y)
    return dist

if __name__=='__main__':
    t=read()
    basic=set(t[6:])|{1<<i for i in range(15)}
    d=metric(basic)
    print(len(basic),[d[i] for i in t[:6]])
    for k in range(1,7):
        vals=[]
        for subset in combinations(range(6),k):
            m=0
            for i in subset:m^=t[i]
            vals.append((d[m],tuple(i+1 for i in subset)))
        print(k,'min',min(vals),'offenders',sorted(pair for pair in vals if pair[0]<=k)[:8])
    for k in range(6):
        print('pair',k+1,[(i+1,j+1) for i,j in combinations(range(58),2) if t[i]^t[j]==t[k]])
