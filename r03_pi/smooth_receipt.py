"""Accept only a clean run from the same explicit input snapshot."""
import ast,base64,json,sys,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,SEEDS,baseline,limits,need
from audit import session,read
from receipt import locate,job


def seal(name):
    limits();folder=locate(name,'smooth')
    package,stage,wrapper=job(folder).read_text().split('\n',2)
    need(stage=="stage='smooth'" and wrapper==(HERE/'cloud.py').read_text(),'wrapper')
    payload=json.loads(zlib.decompress(base64.b64decode(ast.literal_eval(package.removeprefix('payload=')),validate=True)))
    paths={k:HERE/k for k in ('guard.py','stability.py','verify_stability.py','diagonal.py','check_diagonal.py','tight.py','smooth.cpp','smooth_check.cpp')}
    ref=read(HERE/'lead_audit','audit_diagonal');need(ref['all_passed'],'diagonal gate')
    paths.update({'worker.py':HERE/'smooth_worker.py','evaluate.cpp':HERE.parent/'verifier/evaluate.cpp','lille.brent':SEEDS[3]})
    first=read(HERE/'cloud'/ref['job']['run'],'diagonal')[0]
    need(json.loads(payload.pop('initial.json'))=={k:first[k] for k in ('v','mix')},'initial point')
    need(json.loads(payload.pop('other.json'))==[i['lower'] for i in ref['intervals'][1:]],'other frames')
    need(payload=={k:p.read_text() for k,p in paths.items()},'source drift')
    need((folder/'ok.txt').read_text()=='PASS smooth\n','stage')
    report=read(folder,'checked')
    need(len(set(report['negative']))==5 and all(k['unit'].startswith('OK 5625 ') for k in report['schemes'].values()),'controls')
    need(baseline()==287 and not Path('/proc/thread-self/children').read_text().split(),'guard')
    report.update(all_passed=True,scope='Lille 355 divisor grids D=2,6 and tight bracket on 12 fixed frames',auto_submit=False,job=session(folder))
    target=HERE/'lead_audit/audit_smooth.json'
    if target.exists():target=target.with_name(name+'.json')
    with target.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
    print(target.relative_to(HERE),'all_passed=true')

if __name__=='__main__':seal(sys.argv[1])
