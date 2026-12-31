"""Assemble an independent supplementary receipt. No local numerical work."""
import ast,base64,json,sys,zlib,re,datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,SEEDS,baseline,limits,need
from audit import session,read
from receipt import locate,job

def seal(name):
    limits();folder=locate(name,'frame')
    package,stage,wrapper=job(folder).read_text().split('\n',2)
    need(stage=="stage='frame'" and wrapper==(HERE/'cloud.py').read_text(),'wrapper')
    files=json.loads(zlib.decompress(base64.b64decode(ast.literal_eval(package.removeprefix('payload=')),validate=True)))
    paths={k:HERE/k for k in ['bridge.py','guard.py','exterior.py','stability.py','verify_stability.py']}
    paths.update({'worker.py':HERE/'frame_worker.py','evaluate.cpp':HERE.parent/'verifier/evaluate.cpp','lille.brent':SEEDS[3]})
    need(set(files)==set(paths) and all(files[k]==p.read_text() for k,p in paths.items()),'source drift')
    need((folder/'ok.txt').read_text()=='PASS frame\n','incomplete')
    cert=read(folder,'frames_checked');cases=read(folder,'frames')
    need(len(cert['controls'])>=4 and len(cases)==12 and cert['unit_checks']==3,'controls')
    need(baseline()==287 and not Path('/proc/thread-self/children').read_text().split(),'guard')
    result={'job':session(folder),'accounting':'fixed output row scaling bound and constructive SLP cost only','auto_submit':False,
            'cases':len(cases),'witnesses':cert['witnesses'],'negative':cert['controls'],'slp_costs':cert['program']['counts'],
            'slp_gamma':cert['slp_gamma'],'all_passed':True,'sealed':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    dest=HERE/'lead_audit';dest.mkdir(exist_ok=True)
    target=dest/'audit_frame.json'
    if target.exists():target=dest/(name+'.json')
    with target.open('x') as file:json.dump(result,file,indent=2);file.write('\n')
    print(target.relative_to(HERE),'all_passed=true')

if __name__=='__main__': seal(sys.argv[1])
