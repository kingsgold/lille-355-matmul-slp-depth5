"""Python consistency check of finite signed relations. Uses coefficient tuples."""
from itertools import product,combinations,permutations
from collections import defaultdict,Counter
from pathlib import Path
import sys

def plus(v,w,k=1):
    return tuple(x+k*y for x,y in zip(v,w))
def canon(v):
    return max(v,tuple(-x for x in v))
def check(path):
    cnt=Counter()
    rows=Path(path).read_text().splitlines()[1:]
    w=[None]+[tuple(map(int,l.split('|')[2].split())) for l in rows]
    f={i:w[i] for i in range(1,59) if sum(map(abs,w[i]))>1}
    f.update({-i:tuple(int(i==j) for j in range(1,16)) for i in range(1,16)})
    assert len(f)==len(set(map(canon,f.values())))==61
    assert sum(abs(x[3]) for x in w[1:])==15
    assert w[24][3]==w[26][3]==0 and w[19][3]*w[34][3]!=0
    def table(d):
        pairs=defaultdict(set)
        for i,x in d.items():
            for j,y in d.items():
                if j<=i:
                    pairs[canon(plus(x,y))].add((j,i))
                    pairs[canon(plus(x,y,-1))].add((j,i))
        return pairs
    def run(d,idx,pairs,p=None):
        cnt['tables']+=1
        cnt['depth']=max(cnt['depth'],len(idx))
        for co in product((0,1,-1,2,-2),repeat=len(idx)):
            cnt['leaves']+=1
            if 1 not in map(abs,co):continue
            cnt['primitive']+=1
            L=[i for i,k in zip(idx,co) if k]
            x=(0,)*15
            for i,k in zip(idx,co):
                if k:x=plus(x,d[i],k)
            assert any(x)
            if len(L)<=3 and 2 not in map(abs,co):
                assert any(k%2 for k in x)
            for a,b in pairs.get(canon(x),()):
                if 2 in map(abs,co):
                    assert a!=b
                    continue
                if len(L)==2 and sorted(L)==[a,b]:
                    cnt['tautology']+=1
                elif len(L)==1 and L[0] in (24,26):
                    assert (L[0],a,b) in {(24,19,34),(24,26,37),(26,24,37)}
                    cnt['anchor']+=1
                elif len(L)==1 and L[0]==59:
                    assert (a,b) in {(p[0],23),(p[1],60)}
                    cnt['adjacent']+=1
                else:
                    assert p is None and L==[1,3,4,5] and a==b==23
                    assert [k for k in co if k] in ([1,-1,-1,1],[-1,1,1,-1])
                    cnt['exception']+=1
    pairs=table(f)
    for h in (24,26):run(f,[1,2,3,4,5,6,h],pairs)
    for p in permutations((1,3,4,5)):
        d=f.copy()
        z=w[23]
        for j,i in enumerate(p):
            z=plus(z,w[i],1 if i in (1,5) else -1)
            if j<3:d[59+j]=z
        assert z==tuple(-k for k in w[23])
        assert len(set(map(canon,d.values())))==64
        pairs=table(d)
        for h in (24,26):run(d,[2,6,h,59],pairs,p)
    return dict(cnt)
if __name__=='__main__':
    print(check(sys.argv[1] if len(sys.argv) > 1 else 'witnesses/slp_208_depth5.brent'))
