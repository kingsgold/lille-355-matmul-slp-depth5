"""File-only receipt of the exact three-diagonal certificate."""
import ast,base64,json,sys,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,SEEDS,baseline,limits,need
from audit import session,read
from receipt import locate,job


def seal(name):
    limits();folder=locate(name,'diagonal')
    package,stage,wrapper=job(folder).read_text().split('\n',2)
    need(stage=="stage='diagonal'" and wrapper==(HERE/'cloud.py').read_text(),'wrapper')
    payload=json.loads(zlib.decompress(base64.b64decode(ast.literal_eval(package.removeprefix('payload=')),validate=True)))
    paths={k:HERE/k for k in ('guard.py','bridge.py','exterior.py','stability.py','verify_stability.py','diagonal.py','check_diagonal.py')}
    ref=read(HERE/'lead_audit','audit_frame');need(ref['all_passed'],'frame gate')
    paths.update({'frames.json':HERE/'cloud'/ref['job']['run']/'frames.json','worker.py':HERE/'diagonal_worker.py','evaluate.cpp':HERE.parent/'verifier/evaluate.cpp','lille.brent':SEEDS[3]})
    need(payload=={k:p.read_text() for k,p in paths.items()},'source mismatch')
    need((folder/'ok.txt').read_text()=='PASS diagonal\n','stage')
    report=read(folder,'diagonal_checked');log=(folder/'matrix_units.log').read_text().splitlines()
    need(len(log)==2 and all(line.startswith('OK 5625 ') for line in log),'individual witnesses')
    need(len(report['intervals'])==12 and len(set(report['mutants']))==3,'coverage')
    need(baseline()==287 and not Path('/proc/thread-self/children').read_text().split(),'guard')
    report.update(all_passed=True,scope='positive diagonal gauges on the 12 specified integer frames only',auto_submit=False,job=session(folder),unit_checks=log)
    target=HERE/'lead_audit/audit_diagonal.json'
    if target.exists():target=target.with_name(name+'.json')
    with target.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
    print(target.relative_to(HERE),'all_passed=true')

if __name__=='__main__':seal(sys.argv[1])
