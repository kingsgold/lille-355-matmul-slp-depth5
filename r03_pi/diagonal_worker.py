"""Additional numeric guidance plus independent exact replay on public S11 frames."""
import os,sys,resource,subprocess,traceback,json
from pathlib import Path
root=Path(__file__).resolve().parent
if root.name!='s11_r03':raise SystemExit('staged cloud only')
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(10)
resource.setrlimit(resource.RLIMIT_AS,(3221225472,3221225472));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(root))
from guard import need,limits,SEEDS
SEEDS[3]=root/'lille.brent'
import bridge
out=root/'deliver';out.mkdir()

def main():
    limits();w=root/'witnesses';w.mkdir();bridge.make(w)
    import diagonal
    cases=diagonal.run(root,json.loads((root/'frames.json').read_text()))
    (out/'diagonal.json').write_text(json.dumps(cases)+'\n')
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
    result=subprocess.run([sys.executable,'-B','check_diagonal.py'],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=150)
    (out/'cold.log').write_text(result.stdout[-1750:]);need(result.returncode==0,'independent bracket')
    subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-O1','evaluate.cpp','-o','evaluate'],check=True,timeout=90)
    log=[]
    for k in ['fine','compact']:
        p=out/(k+'.brent.txt'); q=subprocess.run([root/'evaluate',p,'3','5','5','58','Q'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=100)
        log.append(q.stdout.strip());(out/'matrix_units.log').write_text('\n'.join(log)+'\n');need(q.returncode==0 and q.stdout.startswith('OK 5625 '),'unit evaluation')
    (out/'ok.txt').write_text('PASS diagonal\n')
try:main()
except Exception:
    (out/'exception.log').write_text(traceback.format_exc()[-1600:]);sys.exit(1)
