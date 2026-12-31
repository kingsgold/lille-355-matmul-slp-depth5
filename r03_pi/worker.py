"""Fresh Colab worker. No support for loading a local job or writing prior rounds."""
import hashlib,json,os,resource,shutil,subprocess,sys,traceback
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parent
if root.name!='s11_r03': raise SystemExit('Colab staged directory only')
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(10)
resource.setrlimit(resource.RLIMIT_AS,(3221225472,3221225472));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(root))
from guard import need,parse,check,limits,SEEDS
from replay import atlas,graph_test,separations,bridge_test
from residual import solve_all
from bridge import make
SEEDS[3]=root/'lille.brent'
out=root/'deliver';out.mkdir();stage=sys.argv[1]

def write(k,v):
    (out/k).write_text(json.dumps(v,sort_keys=True,ensure_ascii=False)+'\n')

def invoke(argv,t=120):
    p=subprocess.run(list(map(str,argv)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=t)
    if p.returncode:
        (out/'error.log').write_text(p.stdout[-2600:]);raise RuntimeError(f'{argv[0]} exit {p.returncode}')
    return p.stdout

def compile_one(name):
    invoke(['g++','-Wall','-Wextra','-Werror','-std=c++20','-O1' if name=='evaluate' else '-O3',name+'.cpp','-o',name])

def lean():
    print('S11 Lean toolchain',flush=True)
    version='4.36.0'; dist='lean-'+version+'-linux'
    url='https://github.com/leanprover/lean4/releases/download/v'+version+'/'+dist+'.tar.zst'
    invoke(['curl','-qfsSL','--proto','=https','--max-time','210',url,'-o','lean.zst'],225)
    if not shutil.which('zstd'):
        invoke(['apt-get','-qq','install','-y','zstd'])
    invoke(['tar','--zstd','-xf','lean.zst','--exclude=*.a','--exclude=*.kmb','--exclude=*/src/*'],220)
    os.environ['PATH']=str(root/dist/'bin')+':'+os.environ['PATH']
    s=invoke(['bash','proof.sh','formal'])
    (out/'proof.log').write_text(s)
    need('version 4.36.0,' in s and 'replaying Barrier' in s and "'Barrier.lille' depends on axioms:" in s,'lean trace')
    print('S11 leanchecker PASS',flush=True)

def audit():
    limits(); hist={}; compile_one('evaluate')
    def verify(p):
        s=p.read_text();v=check(parse(s));r=invoke([root/'evaluate',p,*s.splitlines()[0].split()[1:]])
        need(r.startswith('OK '+str(v)+' '),'C++ cell regression');hist[p.name]=v
    for p in root.glob('*.brent'):verify(p)
    need(len(hist)==10,'public input count')
    print('S11 public regression PASS',flush=True)
    compile_one('graph');compile_one('independent')
    log=invoke([root/'graph',SEEDS[3],root]);(root/'walk.log').write_text(log)
    print('S11',log,flush=True)
    (root/'witnesses').mkdir();make(root/'witnesses')
    for p in (root/'witnesses').glob('*.brent'):verify(p)
    need(len(hist)==20,'bridge file count');write('brent.json',hist)
    files=[root/k for k in ['walk.log','levels.txt','states.txt','bridges.txt','universe.txt']]+list((root/'witnesses').glob('*.brent'))
    write('replay.json',{f.name:hashlib.blake2b(f.read_bytes(),digest_size=32).hexdigest() for f in files})
    data=atlas();ch=root/'independent'
    stats,neg=graph_test(root,ch,data);write('component.json',stats)
    print('S11 dual traversal PASS',flush=True)
    sep,sp,supp,n=separations(root,ch,data);write('separation.json',sep)
    br,m=bridge_test(root,data,sp,supp);write('crossing.json',br)
    failures=[]
    for op,args in neg+n+m:
        try:op(*args)
        except ValueError as e:failures.append(str(e))
        else:raise RuntimeError('mutation survived')
    need(len(failures)==6,'mutation count');write('destructive.json',failures)
    from block_dual import certificate
    write('block_dual.json',certificate(data[1]))
    print('S11 exterior PASS',flush=True)
    for f in ['gaps.txt','dual_levels.txt','AB.txt','AC.txt','BC.txt','atlas.txt']:
        shutil.copyfile(f,out/f)
    cases=solve_all(root,data[3]);write('cuts.json',cases)
    print('S11 cuts',dict(Counter(c['kind'] for c in cases)),flush=True)
    if (root/'orbit.py').exists():
        import orbit
        write('orbits.json',orbit.test(root))
    if (root/'cold_residual.py').exists():
        import cold_residual
        write('cuts_checked.json',cold_residual.verify(root,cases,data[3]))
    if stage=='audit':need((out/'cuts_checked.json').exists() and (out/'orbits.json').exists(),'incomplete audit')

try:
    if stage!='lean':
        try: audit()
        except Exception:
            (out/'math_exception.log').write_text(traceback.format_exc()[-2500:])
            raise
        finally: lean()
    else:
        lean()
    (out/'ok.txt').write_text('PASS '+stage+'\n')
except Exception:
    (out/'exception.log').write_text(traceback.format_exc()[-2600:]);print('S11 failed',traceback.format_exc().splitlines()[-1][:180],flush=True);sys.exit(1)
