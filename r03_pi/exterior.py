"""Independent F2 column tests for the Segre-minor separator. Bit positions use lexicographic order."""
from itertools import combinations, product
from functools import lru_cache
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from guard import SEEDS, need, packed, parse, limits, rank

D = (15,25,15)
PAIRS = [(0,1),(0,2),(1,2)]

def basis(seq):
    keep=[]
    for x in seq:
        if rank(keep+[x])>len(keep):
            keep.append(x)
    return keep

def blocks(terms):
    # Merge only on a shared raw factor, then demand transversality separately.
    left = set(range(len(terms)))
    result=[]
    while left:
        part={min(left)}
        while True:
            add={i for i in left if any(terms[i][a]==terms[j][a] for j in part for a in range(3))}
            if add==part:
                break
            part=add
        result.append(sorted(part)); left-=part
    return result

def bits(x):
    while x:
        low = x&-x
        yield low.bit_length()-1
        x ^= low

def tensor(x,y,width):
    return sum(y<<(i*width) for i in bits(x))

@lru_cache(maxsize=20000)
def wedge(x,y,n):
    return sum(1<<s for s,(i,j) in enumerate(combinations(range(n),2)) if ((x>>i & y>>j)^(x>>j & y>>i)) & 1)

def spaces(terms,parts):
    return [[basis(terms[i][a] for i in block) for a in range(3)] for block in parts]

def dependencies(columns):
    piv={}
    for i,x in enumerate(columns):
        mask=1<<i
        while x:
            high=x.bit_length()
            if high not in piv:
                piv[high]=(x,mask)
                break
            y,a=piv[high]; x ^= y; mask ^= a
        if not x:
            yield mask

def items_for(sp, a, b, terms, parts):
    for i,space in enumerate(sp):
        if terms and len(space[3-a-b])==len(parts[i]):
            for t in parts[i]:
                yield (i,terms[t][a],terms[t][b])
        else:
            for x,y in product(space[a],space[b]):
                yield (i,x,y)

def inspect(sp, a, b, detail=False, terms=None, parts=None):
    items=list(items_for(sp,a,b,terms,parts))
    n=D[b]*(D[b]-1)//2
    def minors(internal):
        for (i,x,y),(j,z,w) in combinations(items,2):
            if (i==j)==internal:
                yield tensor(wedge(x,z,D[a]),wedge(y,w,D[b]),n)
    internal=list(minors(True))
    cross=list(minors(False))
    r=rank(internal)
    if detail:
        pairs=[(i,j) for i,j in combinations(range(len(items)),2) if items[i][0]!=items[j][0]]
        for dep in dependencies(internal+cross):
            q=dep>>len(internal)
            if q:
                print('mixed kernel',[(pairs[h],(items[pairs[h][0]][0],items[pairs[h][1]][0])) for h in bits(q)][:20],q.bit_count())
    return [len(items),rank(tensor(x,y,D[b]) for _,x,y in items),r,len(cross),rank(internal+cross)-r]

if __name__=='__main__':
    limits()
    terms=packed(parse(SEEDS[3].read_text()))
    parts=blocks(terms)
    print('blocks',len(parts),[p for p in parts if len(p)>1])
    sp=spaces(terms,parts)
    for a,b in PAIRS:
        print(a,b,inspect(sp,a,b),inspect(sp,a,b,True,terms,parts),flush=True)
