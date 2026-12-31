"""Dual cloud sweep. Public seed -> two isolated representations -> exact cut certificates."""
from pathlib import Path
from collections import Counter
import sys,resource,os,time,subprocess,json,base64,zlib,traceback
root=Path(__file__).resolve().parent
if root.name!='s11_r03':raise SystemExit('cloud only')
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(10)
resource.setrlimit(resource.RLIMIT_AS,(3221225472,3221225472));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(root))
from guard import SEEDS,check,parse,need,limits
SEEDS[3]=root/'lille.brent'
from replay import atlas,cartesian,lines,verify_states
from cold_residual import encode,size,parity,verify_one
from residual import solve
out=root/'deliver';out.mkdir();stage=sys.argv[1]

def write(name,data): (out/name).write_text(json.dumps(data,separators=(',',':'))+'\n')

def archive(name):
    data=Path(name).read_bytes()
    (out/(name+'.txt')).write_text(base64.b64encode(zlib.compress(data,9)).decode()+'\n')

def run(args,sec):
    started=time.monotonic()
    p=subprocess.run(list(map(str,args)),text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=sec)
    if p.returncode:
        (out/'diagnostic.log').write_text(p.stdout[-2048:]);raise RuntimeError(str(args[0])+' failed '+str(p.returncode))
    print('S11',str(args[0]).split('/')[-1],int(time.monotonic()-started),p.stdout[:150],flush=True)
    return p.stdout

def valid(tokens,subset,items):
    k=len(subset);kind=tokens[0];a=int(tokens[1]);support=list(map(int,tokens[2:]))
    (x,n),(y,m),(z,p)=[encode([items[i][b%3] for i in subset]) for b in (a,a+1,a+2)]
    if not (0<=a<3 and max(n,m,p)<=k-2 and support and all(0<h<2**n for h in support)):return False
    def measured(h):
        rows=[0]*p
        for i in range(k):
            if parity(x[i],h):
                mask=z[i]
                while mask:
                    b=mask&-mask;mask-=b;rows[b.bit_length()-1]^=y[i]
        # Independent elimination: use a row to shorten the columns with a set bit.
        ans=0
        while rows:
            r=rows.pop()
            if r:
                ans+=1; l=r&-r
                for j,v in enumerate(rows):
                    if v&l: rows[j]^=r
        return ans
    if kind=='H':return len(support)==1 and all(measured(i)>k-n for i in range(1,1<<n) if parity(support[0],i))
    if kind!='F':return False
    # An exact uniform cut is a binary subspace minus zero. A nonzero column costs half its size.
    q=len(support)+1
    if q&(q-1) or len(set(support))!=q-1 or len(set(support))+1!=1<<size(support):return False
    return 2*sum(measured(i) for i in support)>(k-1)*q

def sweep(k,items):
    trees=[]
    for prog in ['row','column']:
        log=run([root/prog,k,prog+'.data'],4500)
        trees.append(list(map(int,log.split())))
    need(len(trees[0])==k+1 and trees[0]==trees[1] and Path('column.data').read_bytes()==Path('row.data').read_bytes(),'dual prefix or candidate disagreement')
    stats=list(map(int,run([root/'cuts',k,'row.data','cuts.data'],2100).split()))
    dest=out/f'k{k}.json'; report={'k':k,'nodes':trees[0],'same_tree':True,'stage1_H_F_pending':stats}
    write(dest.name,report)
    count=Counter();extra=[];reject=0; examples=[];seen=0
    with open('row.data') as rows,open('cuts.data') as certs:
        for row,cert in zip(rows,certs,strict=True):
            seen+=1
            if seen%100000==0:print('S11 checked',seen,flush=True)
            s=tuple(map(int,row.split()));c=cert.split()
            need(len(s)==k and list(s)==sorted(set(s)),'invalid subset')
            if c[0]=='?':
                if len(extra)<3000:
                    proof=solve(s,items);extra.append(proof)
                    if proof['kind']!='open':
                        verify_one(proof,items);count[proof['kind']]+=1;continue
                count['open']+=1
                if len(examples)<12:examples.append(s)
            else:
                need(valid(c,s,items),'invalid cut');count[c[0]]+=1
                if reject<5:
                    c[2]='0';need(not valid(c,s,items),'mutation accepted');reject+=1
    need(seen==trees[0][-1]==sum(stats) and reject==5,'subset ledger')
    for f in ['row.data','cuts.data']:
        name=str(k)+'.'+f;Path(f).rename(name);archive(name)
    write('extra'+str(k)+'.json',extra)
    report.update(counts=dict(count),failed_examples=examples,controls=reject,all_certified=not count['open'])
    print('S11 layer',k,dict(count),flush=True);write(dest.name,report)

def main():
    limits();check(parse(SEEDS[3].read_text()))
    for name in ('graph','row','column','cuts'):
        run(['g++','-std=c++20','-O3','-Wall','-Wextra','-Werror',name+'.cpp','-o',name],90)
    run([root/'graph',SEEDS[3],root],180)
    terms,parts,groups,items,allowed,owner,_=atlas();expected,moves=cartesian(terms,parts,groups,items)
    need(moves==72576 and len(expected)==5184 and lines(items)==Path('universe.txt').read_text(),'independent universe')
    verify_states(Path('states.txt').read_text(),expected)
    Path('atlas.txt').write_text(lines([(*t,owner[i],allowed[i]) for i,t in enumerate(items)]))
    for k in ([8] if stage=='extend' else [9]):sweep(k,items)
    (out/'ok.txt').write_text('PASS '+stage+'\n')

try:main()
except Exception:
    (out/'exception.log').write_text(traceback.format_exc()[-2100:]);sys.exit(1)
