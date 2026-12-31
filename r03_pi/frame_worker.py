"""Run deterministic stability search, then reload JSON in a separate interpreter for exact checking."""
import os,sys,subprocess,json,traceback,resource
from pathlib import Path
root=Path(__file__).resolve().parent
if root.name!='s11_r03': raise SystemExit('Colab only')
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(10)
resource.setrlimit(resource.RLIMIT_AS,(3221225472,3221225472));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(root))
from guard import need,parse,check,limits,SEEDS
out=root/'deliver';SEEDS[3]=root/'lille.brent'

def exact():
    import verify_stability as v
    cases=json.loads((out/'frames.json').read_text())
    cert=v.solve(root,out,cases)
    for k in ['fine','compact','slp']:
        p=out/(k+'.brent.txt')
        run=subprocess.check_output([root/'evaluate',p,'3','5','5','58','Q' if k!='slp' else 'Z'],text=True)
        need(run.startswith('OK 5625 '),'matrix unit')
    # Corrupt an arithmetic instruction rather than just the final operation count.
    circuit=cert['program']['programs'][0]
    proof=json.loads(json.dumps(circuit));proof['ops'][0][0]*=-1
    u=[q[0] for q in parse((out/'slp.brent.txt').read_text())[2]]
    try:v.replay(proof,u)
    except ValueError:cert['controls'].append('SLP sign')
    else:raise ValueError('bad SLP accepted')
    cert['unit_checks']=3
    (out/'frames_checked.json').write_text(json.dumps(cert)+'\n')

def main():
    limits();out.mkdir()
    import bridge
    path=root/'witnesses';path.mkdir();bridge.make(path)
    subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-O1','evaluate.cpp','-o','evaluate'],check=True,timeout=90)
    import stability
    data=stability.solve(root);(out/'frames.json').write_text(json.dumps(data)+'\n')
    proc=subprocess.run([sys.executable,'-IB','worker.py','cold'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=150)
    (out/'cold.log').write_text(proc.stdout[-2200:]);need(proc.returncode==0,'cold frame replay')
    (out/'ok.txt').write_text('PASS frame\n')

if sys.argv[1]=='cold':exact()
else:
    try:main()
    except Exception:
        (out/'exception.log').write_text(traceback.format_exc()[-2200:]);sys.exit(1)
