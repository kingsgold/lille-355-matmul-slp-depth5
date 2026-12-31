"""Cold structural checks: reconstruct each small block from all rank-one bases, without flip traversal."""
import sys
from itertools import combinations, product
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import rank, need, SEEDS, limits, parse, packed
from exterior import blocks, tensor, spaces, PAIRS, bits

def xorall(seq):
    v=0
    for x in seq:
        v ^= x
    return v

def unroll(v):
    pool=[0]
    for x in v:
        pool += [y^x for y in pool]
    return pool

def matrix(x,y):
    return tensor(x,y,25)

def split(t):
    x=y=0
    for i in range(25):
        row=(t>>(25*i))&((1<<25)-1)
        if row:
            if y and row!=y:
                return None
            x |= 1<<i
            y=row
    return (x,y) if y else None

def bases(block):
    k=len(block)
    a=next(s for s in range(3) if rank(t[s] for t in block)==k)
    b,c=(a+1)%3,(a+2)%3
    pairs=[matrix(t[b],t[c]) for t in block]
    need(rank(pairs)==k,'not full')
    ones={y:split(y) for y in unroll(pairs) if split(y)}
    all_states=[]
    for chosen in combinations(ones,k):
        which={p:i for i,p in enumerate(unroll(chosen))}
        if len(which)!=1<<k:
            continue
        state=[]
        for j,p in enumerate(chosen):
            t=[0]*3
            t[b],t[c]=ones[p]
            t[a]=xorall(old[a] for old,q in zip(block,pairs) if (which[q]>>j)&1)
            state.append(tuple(t))
        all_states.append(tuple(sorted(state)))
    need(tuple(sorted(block)) in all_states,'missing starting block')
    return sorted(all_states)

def catalogue(terms):
    parts=blocks(terms)
    sp=spaces(terms,parts)
    for s,t in combinations(sp,2):
        for a in range(3):
            need(rank(s[a]+t[a])==len(s[a])+len(t[a]),'intersecting blocks')
    groups=[bases([terms[i] for i in part]) for part in parts]
    items=sorted({t for g in groups for row in g for t in row})
    allowed=[0]*len(items)
    owner={}
    for i,g in enumerate(groups):
        for j,row in enumerate(g):
            for t in row:
                pos=items.index(t)
                need(owner.setdefault(pos,i)==i,'ambiguous term')
                allowed[pos]|=1<<j
    return parts,groups,items,allowed,owner

def fits(indices,allowed,owner):
    possible={}
    for i in indices:
        b=owner[i]
        possible[b]=possible.get(b,-1)&allowed[i]
        if not possible[b]:
            return False
    return True

def deficient(items,allowed,owner,max_size):
    # For each prefix, a still-independent mode forces the last entry into its span.
    idx=[{} for _ in range(3)]
    for i,t in enumerate(items):
        for a,x in enumerate(t):
            idx[a][x]=idx[a].get(x,0)|(1<<i)
    for size in range(2,max_size+1):
        for S in combinations(range(len(items)-1),size-1):
            possible=((1<<len(items))-1) ^ ((1<<(S[-1]+1))-1)
            for a in (1,0,2):
                vec=[items[i][a] for i in S]
                if rank(vec)==len(S):
                    hit=0
                    for x in unroll(vec):
                        hit |= idx[a].get(x,0)
                    possible &= hit
                    if not possible:
                        break
            for i in bits(possible):
                if fits((*S,i),allowed,owner):
                    yield (*S,i)

if __name__=='__main__':
    limits()
    terms=packed(parse(SEEDS[3].read_text()))
    parts,g,items,allow,owner=catalogue(terms)
    print('groups',[(p,len(x),len(set(t for s in x for t in s))) for p,x in zip(parts,g) if len(p)>1],len(items))
    bad=list(deficient(items,allow,owner,4))
    print('deficient', len(bad), [[(owner[i],items[i]) for i in S] for S in bad[:6]])
