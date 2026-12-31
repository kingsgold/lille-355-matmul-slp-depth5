"""Reconstruct the Cartesian component and the pair-space certificates without trusting the walk."""
from collections import Counter, deque
from itertools import combinations, product
import math
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import need, check, parse, packed, SEEDS, mask, rank, HERE
from exterior import D, PAIRS, spaces, items_for, inspect, tensor
from slices import catalogue, xorall, deficient

WEIGHTS={6:2,11:2,32:3,35:2,36:3,49:2}
PATCH=[22,40,44,47,52]

def projective(v):
    lead=next(x for x in v if x)
    need(abs(lead)==1,'not ternary')
    return tuple(x*lead for x in v)

def atlas():
    scheme=parse(SEEDS[3].read_text()); terms=packed(scheme)
    parts,groups,items,allowed,owner=catalogue(terms)
    need(len(parts)==50 and {i:len(p) for i,p in enumerate(parts) if len(p)>1}==WEIGHTS,'weight data')
    sp=spaces(terms,parts)
    for i,p in enumerate(parts):
        sizes=list(map(len,sp[i]))
        need(max(sizes)==len(p),'no full mode')
        # Actual subspace dimensions over Q cannot exceed the number of different signed lines here.
        for a,d in enumerate(sizes):
            need(len({projective(scheme[2][j][a]) for j in p})==d,'changed integer dimension')
    return terms,parts,groups,items,allowed,owner,sp

def neighbors(state):
    for i,j in combinations(range(len(state)),2):
        for a in range(3):
            if state[i][a]!=state[j][a]:
                continue
            for b in range(3):
                if a==b:
                    continue
                c=3-a-b
                arr=[list(t) for t in state]
                arr[i][b]^=state[j][b];arr[j][c]^=state[i][c]
                need(all(all(t) for t in arr),'zero under flip')
                yield tuple(sorted(tuple(t) for t in arr))

def cartesian(terms,parts,groups,items):
    atlas=[];moves=0
    total=math.prod(map(len,groups))
    for p,g in zip(parts,groups,strict=True):
        start=tuple(sorted(terms[j] for j in p))
        q=deque([start]);dist={start:0}; graph_edges=0
        while q:
            s=q.popleft()
            for t in neighbors(s):
                graph_edges+=1
                need(t in g,'escaped local rank-one bases')
                if t not in dist:
                    dist[t]=dist[s]+1; q.append(t)
        need(len(dist)==len(g),'disconnected local atlas')
        moves+=graph_edges*(total//len(g))
        atlas.append([(sum(1<<items.index(t) for t in s),k) for s,k in dist.items()])
    expect={}
    for choice in product(*atlas):
        m=sum(p[0] for p in choice)
        need(m.bit_count()==58 and m not in expect,'overlap in atlas')
        expect[m]=sum(p[1] for p in choice)
    return expect,moves

def verify_states(raw,expected):
    found={}
    for row in raw.splitlines():
        d,hi,lo=map(int,row.split()); m=(hi<<64)|lo
        need(0<=hi<1<<64 and 0<=lo<1<<64 and m not in found,'invalid mask')
        found[m]=d
    need(found==expected,'component or distances')

def lines(terms):
    return ''.join(' '.join(map(str,t))+'\n' for t in terms)

def run(exe,key,p):
    return subprocess.check_output([exe,key,p],text=True,timeout=90)

def verify_profile(raw,other):
    need(raw==other,'independent traversal mismatch')
    rows=[list(map(int,x.split())) for x in raw.splitlines()]
    need([r[0] for r in rows]==list(range(8)) and rows[0]==[0,1,0,0],'profile')
    need(all(r[2]==0 for r in rows[:5]),'small move not certified')
    need([r[3] for r in rows]==[0,0,0,0,0,0,3,354],'unexpected double-defect counts')
    return rows

def graph_test(root,checker,atlas_data):
    terms,parts,groups,items,allowed,owner,_=atlas_data
    expect,moves=cartesian(terms,parts,groups,items)
    need(lines(items)==(root/'universe.txt').read_text(),'term pool mismatch')
    states=(root/'states.txt').read_text()
    verify_states(states,expect)
    log=(root/'walk.log').read_text().splitlines()
    need(log[0]==f'graph {len(expect)} states, {moves} directed flips, max distance {max(expect.values())}, terms {len(items)}','walk totals')
    p=root/'atlas.txt'; p.write_text(lines([(*t,owner[i],allowed[i]) for i,t in enumerate(items)]))
    # Pairwise co-occurrence suffices here: check maximal cliques within every small block.
    for j,g in enumerate(groups):
        labels=[i for i in range(len(items)) if owner[i]==j]
        for sz in (3,4):
            for u in combinations(labels,sz):
                if all(allowed[a]&allowed[b] for a,b in combinations(u,2)):
                    need(any(all(items[i] in state for i in u) for state in g),'spurious clique')
    need(not list(deficient(items,allowed,owner,4)),'third prefix check')
    other=run(checker,'atlas',p); (root/'dual_levels.txt').write_text(other)
    levels=verify_profile((root/'levels.txt').read_text(),other)
    gaps=(root/'gaps.txt').read_text().splitlines()
    need(len(gaps)==len(set(gaps))==357 and sorted(gaps)==sorted((root/'atlas.txt.gaps').read_text().splitlines()),'disagreement on exact gap sets')
    return {'component':len(expect),'outgoing_arcs_total':moves,'distance_histogram':dict(sorted(Counter(expect.values()).items())),
            'pool':len(items),'blocks':dict(Counter(map(len,parts))),'local_state_counts':dict(Counter(map(len,groups))),
            'profiles_k_nodes_deficient_double':levels,'two_counters_equal':True,'depth':7},[(verify_states,(states.split('\n',1)[1],expect)),(verify_profile,(other.replace('0 1 0 0','0 2 0 0'),other))]

def separations(root,checker,atlas_data):
    terms,parts,_,_,_,_,sp=atlas_data
    evidence={}; pairdata={}; attacks=[]
    for a,b in PAIRS:
        key='ABC'[a]+'ABC'[b]
        items=list(items_for(sp,a,b,terms,parts))
        f=root/(key+'.txt'); f.write_text(f'{D[a]} {D[b]}\n'+lines(items))
        other=list(map(int,run(checker,'segre',f).split()))
        stats=inspect(sp,a,b,False,terms,parts)
        need(other==stats,'row/column rank disagreement')
        n,r,h,c,q=stats
        need(n==r and h==sum(math.comb(len(bx[a]),2)*math.comb(len(bx[b]),2) for bx in sp),'block ranks')
        need(c-q==int(key=='AC'),'unexpected mixed kernel')
        evidence[key]=dict(width=n,rank=r,internal_rank=h,mixed_columns=c,mixed_increment=q)
        pairdata[key]=[tensor(x,y,D[b]) for _,x,y in items]
        # Removing independence must not pass the certificate.
        dup=pairdata[key][:-1]+pairdata[key][:1]
        attacks.append((need,(rank(dup)==n,'duplicated pair column '+key)))
    ac=list(items_for(sp,0,2,terms,parts))
    supp=[]
    for j in PATCH:
        b=next(i for i,p in enumerate(parts) if j in p)
        supp.append(ac.index((b,terms[j][0],terms[j][2])))
    need(len({ac[i][0] for i in supp})==5,'bridge does not span five blocks')
    return evidence,pairdata,supp,attacks

def signed_identity(orig,ids,signs,x,y):
    for i,j in product(range(15),repeat=2):
        need(x[i]*y[j]==sum(s*orig[h][0][i]*orig[h][2][j] for h,s in zip(ids,signs,strict=True)),'bridge sign or support')

def bridge_test(root,atlas_data,subspaces,supp):
    terms,_,_,items,_,_,_=atlas_data
    recs=[list(map(int,line.split())) for line in (root/'bridges.txt').read_text().splitlines()]
    need(len(recs)==1,'unexpected seed bridge count')
    mode,y,x,*ids=recs[0]
    need(mode==1 and ids==PATCH,'bridge index mismatch')
    need(tensor(x,y,15)==xorall(subspaces['AC'][i] for i in supp),'kernel witness')
    orig=parse(SEEDS[3].read_text())[2]
    signs=[1,1,1,1,-1]; sample=parse((root/'witnesses/p22_Z.brent').read_text())[2]
    xx,_,yy=sample[22]
    need((mask(xx),mask(yy))==(x,y),'crossing reduction')
    signed_identity(orig,ids,signs,xx,yy)
    tested={};outside={}
    for p in ids:
        zw=parse((root/f'witnesses/p{p}_Z.brent').read_text())
        fw=parse((root/f'witnesses/p{p}_F2.brent').read_text())
        need(zw[1]=='Z' and fw[1]=='F2' and packed(zw)==packed(fw),'bad lift')
        for sch in [zw,fw]:
            tested[f'{p}_{sch[1]}']=check(sch)
        new=packed(fw)
        need([i for i,t in enumerate(new) if terms[i]!=t]==ids and len(set(terms)&set(new))==53,'arity')
        need(new[p] not in items and new[p]==(x,terms[p][1],y),'not outside atlas')
        need([i for i,t in enumerate(zw[2]) if orig[i]!=t]==ids,'integer patch')
        counts=[]
        for (a,b),key in zip(PAIRS,('AB','AC','BC'),strict=True):
            base=subspaces[key]
            counts.append(sum(rank(base+[tensor(t[a],t[b],D[b])])>len(base) for t in new))
        need(counts[0]>=2 and counts[1]==0 and counts[2]>=2,'escape patterns')
        outside[p]=counts
    bad=signs.copy();bad[-1]=1
    return {'terms':ids,'basis_positions_AC':supp,'equations':tested,'outside_AB_AC_BC':outside},[(signed_identity,(orig,ids,bad,xx,yy))]
