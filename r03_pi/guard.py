"""Read-only intake, exact regression and immutable manifest; no imports from earlier rounds."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import resource
import sys
from fractions import Fraction
from itertools import product

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MANIFEST = HERE/'baseline_manifest.json'
HISTORY = ROOT/'r00_phase0'/'witnesses'
SEEDS = [HISTORY/'355_58_Z.brent', *(ROOT/'r02'/'inputs'/f'{n}.brent' for n in ['km','at2','lille'])]
SAMPLES = sorted((ROOT/'r02'/'trial').glob('*.brent'))

def need(ok, message):
    if not ok:
        raise ValueError(message)

def limits():
    need(len(os.sched_getaffinity(0)) == 1 and os.nice(0)>=10, 'need single core / nice')
    need(0 < resource.getrlimit(resource.RLIMIT_AS)[0] <= 3221225472, 'address limit')
    for var in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):
        need(os.environ.get(var) == '1',var)

def inventory():
    roots = [ROOT/name for name in ('r00_phase0','r01','r02','lead_audit','tools','verifier','data/official')]
    entries = {}
    paths = [ROOT/'AGENTS.md', ROOT/'RESEARCH_BRIEF.md']
    for base in roots:
        need(not base.is_symlink(), 'linked root')
        if base.exists():
            paths.extend(base.rglob('*'))
    for p in sorted(paths):
        need(not p.is_symlink() and p.resolve() == p, 'linked input')
        if p.is_dir():
            continue
        buf = p.read_bytes()
        entries[p.relative_to(ROOT).as_posix()] = [len(buf),hashlib.blake2b(buf,digest_size=32).hexdigest()]
    for fname in ('r00_phase0/baseline_manifest.json','r02/baseline_manifest.json'):
        for rel, value in json.loads((ROOT/fname).read_text()).items():
            if isinstance(value, dict):
                need(entries[rel] == [value['bytes'],value['blake2b_256']],rel)
            else:
                need(entries[rel][1] == value,rel)
    for r in ('01','02'):
        need(json.loads((ROOT/f'lead_audit/audit_r{r}.json').read_text())['all_passed'] is True, 'prior audit')
    return entries

def baseline():
    data = inventory()
    need(data == json.loads(MANIFEST.read_text()),'baseline drift')
    return len(data)

def parse(raw):
    head,*rows = raw.splitlines()
    v,m,n,p,r,ring = head.split()
    m,n,p,r = map(int,(m,n,p,r))
    need(v=='brent-v1' and ring in {'F2','Z','Q'} and len(rows)==r and min(m,n,p,r)>0,'header')
    terms=[]
    for line in rows:
        term = []
        for size,part in zip((m*n,n*p,m*p), line.split('|'), strict=True):
            atoms = part.split()
            need(len(atoms)==size and all(re.fullmatch('-?[0-9]+(?:/[1-9][0-9]*)?',x) for x in atoms), 'coefficient')
            vec = [Fraction(x) if ring=='Q' else int(x) for x in atoms]
            need(any(vec) and (ring!='F2' or set(vec)<={0,1}),'bad factor')
            term.append(vec)
        terms.append(term)
    return (m,n,p),ring,terms

def check(scheme):
    (m,n,p),ring,terms=scheme
    # Accumulate elementary products into independent output slices. Test all zero coefficients too.
    coeff = [[0]*(m*n*n*p) for _ in range(m*p)]
    for term in terms:
        a,b,c = [[(i,x) for i,x in enumerate(f) if x] for f in term]
        for (i,x),(j,y),(k,z) in product(a,b,c):
            coeff[k][i*n*p+j] += x*y*z
    for i,j,k in product(range(m),range(n),range(p)):
        coeff[i*p+k][(i*n+j)*n*p+j*p+k] -= 1
    need(all((z%2 if ring=='F2' else z)==0 for row in coeff for z in row), 'Brent mismatch')
    return (m*n*p)**2

def mask(vec):
    return sum((x%2)<<i for i,x in enumerate(vec))

def packed(scheme):
    shape,ring,terms = scheme
    need(shape==(3,5,5) and len(terms)==58 and ring in ('Z','F2'),'not 355/58')
    mats = [tuple(map(mask,term)) for term in terms]
    need(all(all(t) for t in mats) and len(set(mats))==58,'bad reduction')
    return mats

def rank(rows):
    piv={}
    for x in rows:
        while x and x.bit_length() in piv:
            x ^= piv[x.bit_length()]
        if x:
            piv[x.bit_length()]=x
    return len(piv)

def intake():
    history=sorted(HISTORY.glob('*.brent'))
    need(len(history)==9 and len(SAMPLES)==16,'witness counts')
    old = {p.name:check(parse(p.read_text())) for p in history}
    new = {}
    for p in SEEDS + SAMPLES:
        scheme = parse(p.read_text())
        need(check(scheme) == 5625,'equations')
        data = packed(scheme)
        # In particular, the 58 pair products in each flattening must be independent.
        for a,b in ((0,1),(1,2),(0,2)):
            need(rank(sum(t[b]<<(25*i) for i in range(25) if (t[a]>>i)&1) for t in data)==58,'dependent pair')
        new[p.stem] = data
    return old,new

def destructive():
    orig=SAMPLES[0].read_text().splitlines()
    swapped=orig.copy(); t=swapped[1].split(' | '); t[0],t[2]=t[2],t[0];swapped[1]=' | '.join(t)
    flip=orig.copy(); flip[1]=str(1-int(flip[1][0]))+flip[1][1:]
    missing=orig[:-1]; missing[0]=missing[0].replace('58','57')
    out=[]
    for label,lines in [('bit',flip),('drop_and_recount',missing),('transpose_AC_one',swapped),('float',[orig[0],'0.5'+orig[1][1:]]+orig[2:])]:
        try:
            check(parse('\n'.join(lines)))
        except ValueError as e:
            out.append([label,str(e)])
        else:
            raise ValueError('escaped: '+label)
    return out

if __name__=='__main__':
    limits()
    if sys.argv[1:]==['freeze']:
        data=inventory()
        with MANIFEST.open('x') as f:
            json.dump(data,f,indent=1);f.write('\n')
    else:
        need(sys.argv[1:]==['check'],'freeze or check')
    print('protected',baseline())
    old,new=intake()
    print('historical',len(old),sum(old.values()),'seeds+samples',len(new),'controls',destructive())
