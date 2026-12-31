"""Cloud closure of the residual 30 patches, rebuilt from the public binary seed and support labels."""
import os,sys,subprocess,json,traceback,resource
from pathlib import Path
root=Path(__file__).resolve().parent
if root.name!='s11_r03':raise SystemExit('staged cloud only')
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(10)
resource.setrlimit(resource.RLIMIT_AS,(3221225472,3221225472));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(root))
from guard import need,parse,check,limits,SEEDS,rank
from replay import atlas,cartesian
from residual import compress
from cold_residual import encode
from slices import fits
SEEDS[3]=root/'lille.brent'
out=root/'deliver';out.mkdir()

def call(argv):
    p=subprocess.run(list(map(str,argv)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=290)
    if p.returncode:
        (out/'diagnostic.log').write_text(p.stdout[-1900:]);raise RuntimeError(str(argv[0])+' failed')
    return p.stdout

def main():
    limits();check(parse(SEEDS[3].read_text()))
    orig,parts,groups,items,allowed,owner,_=atlas()
    states,_=cartesian(orig,parts,groups,items)
    patches=json.loads((root/'extra9.json').read_text())
    need(len(patches)==len({tuple(c['S']) for c in patches})==30,'coverage')
    # Positive controls with slice dimension 6 admitting 6-, 7- and 8-term constructions.
    diag=[(1<<i,1<<i,1<<i) for i in range(6)]
    extra=[(3,4,8),(24,1,2)]
    samples=[diag+extra[:i] for i in range(3)]
    for c in patches:
        s=c['S'];mask=sum(1<<i for i in s)
        need(c['kind']=='open' and len(set(s))==9 and fits(s,allowed,owner) and any(mask&m==mask for m in states),'not a graph subset')
        rows=[items[i] for i in s]
        alt=[encode(col) for col in zip(*rows)]
        need([x[1] for x in alt]==[6]*3==c['dims'],'wrong dimensions')
        q=compress(rows);need(q==list(zip(*(x[0] for x in alt))),'coordinate disagreement');samples.append(q)
    path=out/'patches.txt'
    with path.open('x') as f:
        print(len(samples),file=f)
        for q in samples:
            print(len(q),file=f)
            for row in q:print(*row,file=f)
    profiles=[]
    for name in ['planes','plane_check']:
        call(['g++','-std=c++20','-Wall','-Wextra','-Werror','-O3',name+'.cpp','-o',name])
        result=call([root/name,path]);(out/(name+'.txt')).write_text(result)
        profiles.append([list(map(int,r.split())) for r in result.splitlines()])
    need(len(profiles[0])==33 and profiles[0]==profiles[1],'independent plane rank discrepancy')
    ctl=profiles[0][:3];answer=profiles[0][3:]
    need(all(p[3:]==[6,1] for p in ctl),'positive recovery')
    def valid(p):
        d,n,m,r,ok=p
        return 0<=d<=r<6 and ok==0 and m==n*(n-1)//2 and n>0
    for i in range(3):
        broken=answer[i].copy();broken[3]=6
        need(not valid(broken),'bad maximum accepted')
    summary={'all_excluded':all(map(valid,answer)),'profiles':answer,'positive':ctl,'negative':3,'pairs':sum(x[2] for x in answer),'source_labels':[p['S'] for p in patches]}
    (out/'planes.json').write_text(json.dumps(summary)+'\n')
    (out/'ok.txt').write_text('PASS planes\n')
try:main()
except Exception:
    (out/'exception.log').write_text(traceback.format_exc()[-2300:]);sys.exit(1)
