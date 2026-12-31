"""Recover an integer crossing from the seed. All indices here are zero based."""
from itertools import product
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import need, check, packed, parse, SEEDS, rank, limits
from exterior import tensor

IDS=(22,40,44,47,52)
SIGN={22:1,40:1,44:1,47:1,52:-1}

def unit(pos,neg=()):
    return [int(i in pos)-int(i in neg) for i in range(15)]

X=unit([10,12,13]); Y=unit([14],[11])

def build(terms,pivot,weights):
    nxt=deepcopy(terms)
    for j in IDS:
        if j==pivot:
            nxt[j][0]=X.copy(); nxt[j][2]=Y.copy()
            nxt[j][1]=[v*weights[pivot] for v in terms[pivot][1]]
        else:
            nxt[j][1]=[x-weights[pivot]*weights[j]*y for x,y in zip(terms[j][1],terms[pivot][1],strict=True)]
    return nxt

def encode(terms,ring):
    rows=['brent-v1 3 5 5 58 '+ring]
    for t in terms:
        rows.append(' | '.join(' '.join(str(x if ring=='Z' else x%2) for x in v) for v in t))
    return '\n'.join(rows)+'\n'

def make(out):
    base=parse(SEEDS[3].read_text()); check(base)
    terms=base[2]
    need(all(sum(SIGN[k]*terms[k][0][i]*terms[k][2][j] for k in IDS)==X[i]*Y[j] for i,j in product(range(15),repeat=2)), 'false signed identity')
    old=packed(base)
    need(rank(old[i][1] for i in IDS)==5,'not independent')
    for pivot in IDS:
        alt=build(terms,pivot,SIGN)
        for ring in ['Z','F2']:
            result=encode(alt,ring)
            parsed=parse(result); check(parsed)
            need(len(set(packed(parsed)) & set(old))==53,'not a five-term step')
            with (out/f'p{pivot}_{ring}.brent').open('x') as f:
                f.write(result)

if __name__=='__main__':
    limits()
    d=Path(sys.argv[1]);d.mkdir(exist_ok=False);make(d)
