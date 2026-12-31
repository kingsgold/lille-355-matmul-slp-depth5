"""Cloud-only k9 sweep, independent full tree, cut replay and explicit exceptions ledger."""
from pathlib import Path
from collections import Counter
import sys,resource,os,time,subprocess,json,base64,zlib,traceback,lzma
root=Path(__file__).resolve().parent
if root.name!='s11_r03':raise SystemExit('cloud only')
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(10)
resource.setrlimit(resource.RLIMIT_AS,(3221225472,3221225472));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(root))
from guard import SEEDS,check,parse,need,limits
SEEDS[3]=root/'lille.brent'
from replay import atlas,cartesian,lines,verify_states
from cold_residual import verify_one
from residual import solve
out=root/'deliver';out.mkdir()

def write(name,data): (out/name).write_text(json.dumps(data,separators=(',',':'))+'\n')

def archive(src,name):
    raw=Path(src).read_bytes();data=lzma.compress(raw,preset=4)
    need(lzma.decompress(data)==raw,'archive round trip')
    (out/name).write_text(base64.b64encode(data).decode()+'\n')

def run(args,sec):
    started=time.monotonic()
    p=subprocess.run(list(map(str,args)),text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=sec)
    if p.returncode:
        (out/'diagnostic.log').write_text(p.stdout[-2048:]);raise RuntimeError(str(args[0])+' failed '+str(p.returncode))
    with (out/'commands.log').open('a') as f:print(str(args[0]).split('/')[-1],int(time.monotonic()-started),p.stdout[:125].strip(),file=f)
    return p.stdout

def main():
    limits();check(parse(SEEDS[3].read_text()))
    for name in ('graph','row','column','cuts','quotient9','verify9'):
        run(['g++','-std=c++20','-O3','-Wall','-Wextra','-Werror',name+'.cpp','-o',name],90)
    run([root/'graph',SEEDS[3],root],180)
    terms,parts,groups,items,allowed,owner,_=atlas();expected,moves=cartesian(terms,parts,groups,items)
    need(moves==72576 and len(expected)==5184 and lines(items)==Path('universe.txt').read_text(),'independent universe')
    verify_states(Path('states.txt').read_text(),expected)
    Path('atlas.txt').write_text(lines([(*t,owner[i],allowed[i]) for i,t in enumerate(items)]))
    profiles=[]
    for prog in ['row','column']:
        profiles.append(list(map(int,run([root/prog,9,prog+'.data'],2450).split())))
    need(len(profiles[0])==10 and profiles[0]==profiles[1] and Path('column.data').read_bytes()==Path('row.data').read_bytes(),'dual tree or labels')
    totals=list(map(int,run([root/'cuts',9,'row.data','raw.data'],900).split()))
    q,o=map(int,run([root/'quotient9'],500).split())
    n,h,f,v,u,controls=map(int,run([root/'verify9'],900).split())
    need(controls>=5 and q==v and u==o and n==profiles[0][-1] and totals==[h,f,q+u],'cut agreement')
    extra=[];cnt=Counter(H=h,F=f,Q=q);unresolved=[]
    with open('row.data') as rows,open('open.data') as notyet:
        pending=set(map(int,notyet));need(len(pending)==u,'open count')
        for j,row in enumerate(rows):
            if j not in pending:continue
            s=tuple(map(int,row.split()))
            if len(extra)<4000:
                proof=solve(s,items);extra.append(proof)
                if proof['kind']!='open':verify_one(proof,items);cnt[proof['kind']]+=1;continue
            cnt['open']+=1
            if len(unresolved)<16:unresolved.append(s)
    write('extra9.json',extra)
    write('k9.json',dict(k=9,nodes=profiles[0],same_tree=True,stage1_H_F_pending=totals,counts=dict(cnt),controls=controls,failed_examples=unresolved,all_certified=not cnt['open'],format='XZ then Base64'))
    for typ in ['row','cuts']:archive(typ+'.data','9.'+typ+'.data.txt')
    (out/'ok.txt').write_text('PASS bounds\n')
try:main()
except Exception:
    (out/'exception.log').write_text(traceback.format_exc()[-2100:]);sys.exit(1)
