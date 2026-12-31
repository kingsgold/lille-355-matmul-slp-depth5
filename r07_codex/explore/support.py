from pathlib import Path
from collections import Counter,defaultdict
rows=Path('../r06_codex/results/integer.brent').read_text().splitlines()[1:]
a,b,c=zip(*[[list(map(int,k.split())) for k in r.split('|')] for r in rows])
for i,w in enumerate(zip(*c),1):
    print('W%2d'%i,' '.join('%+d'%(j*q) for j,q in enumerate(w,1) if q))
for i,w in enumerate(c,1):
    print('%2d'%i,' '.join('%+d'%(j*q) for j,q in enumerate(w,1) if q))
