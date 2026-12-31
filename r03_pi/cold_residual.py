"""Independent exact checker. Counts binary spans as sets, never imports the LP solver or eliminator."""
from collections import Counter,defaultdict
from copy import deepcopy
from itertools import product


def require(b):
    if not b: raise ValueError('residual certificate mismatch')

def span(xs):
    v={0}
    for x in xs:
        v |= {u^x for u in v}
    return v

def size(xs):
    return len(span(xs)).bit_length()-1

def encode(col):
    rep={0:0}
    for x in col:
        if x not in rep:
            n=len(rep)
            rep.update({y^x:t+n for y,t in rep.items()})
    return [rep[x] for x in col],len(rep).bit_length()-1

def parity(x,y):
    return bin(x&y).count('1')%2

def verify_one(cert,items):
    s=cert['S']; k=len(s); a=cert['a']
    require(k in [6,7] and a in [0,1,2] and list(s)==sorted(set(s)))
    (u,m),(v,n),(w,p)=[encode([items[i][j%3] for i in s]) for j in (a,a+1,a+2)]
    require(max(m,n,p)<=k-2)
    def slice_at(h):
        rows=[0]*n
        for l in range(k):
            if parity(h,u[l]):
                for r in range(n):
                    if v[l]>>r&1: rows[r]^=w[l]
        return rows
    if cert['kind']=='dual':
        weights=cert['weights'];cost=cert['cost']
        require(weights and type(cost) is int and cost>0)
        require(all(type(i) is type(t) is int and 0<i<2**m and t>0 for i,t in weights))
        # Nonnegative multipliers on contraction rank lower bounds; each new term costs at most cost.
        for y in range(1,2**m):
            require(sum(t for i,t in weights if parity(i,y))<=cost)
        val=sum(size(slice_at(i))*t for i,t in weights)
        require(val==cert['value'] and val>(k-1)*cost)
    elif cert['kind']=='quotient':
        require(m==k-2)
        L={sum(x<<(r*p) for r,x in enumerate(slice_at(i))) for i in range(2**m)}
        require(len(L)==2**m)
        cells=defaultdict(list)
        for x,y in product(range(1,2**n),range(1,2**p)):
            z=sum(y<<(r*p) for r in range(n) if x>>r&1)
            cells[min(z^w for w in L)].append(z)
        alone=cells.pop(0,[])
        require(size(alone)==cert['inside']<m)
        hist=Counter(size(alone+g) for g in cells.values())
        require(max(hist,default=0)<=m and sorted(hist.items())==[tuple(q) for q in cert['hist']])
    else:
        raise ValueError('uncertified subset')

def verify(folder,cases,items):
    wanted={tuple(map(int,r.split())) for r in (folder/'atlas.txt.gaps').read_text().splitlines()}
    require({tuple(c['S']) for c in cases}==wanted and len(cases)==len(wanted)==357)
    tally=Counter();bad=[]
    for c in cases:
        verify_one(c,items);tally[str(len(c['S']))+'_'+c['kind']]+=1
        mutant=deepcopy(c)
        if mutant['kind']=='dual': mutant['cost']=0
        else: mutant['hist']=[]
        try: verify_one(mutant,items)
        except ValueError: bad.append(c['kind'])
        else: raise ValueError('unchecked mutation')
    return dict(exact=dict(tally),mutants_rejected=len(bad))
