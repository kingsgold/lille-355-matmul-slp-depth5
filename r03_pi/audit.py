"""Local intake of Colab evidence. No local search, compilation, proof replay or tensor arithmetic."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import ast
import base64
import zlib
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,baseline,limits,need
from receipt import locate,job,private

def sources():
    def get(k):
        data=json.loads((HERE/'public'/(k+'.json')).read_text());need(data['url'].startswith('https://'),'URL')
        return data['extract']
    alpha=get('alpha')['tables'];arai=get('arai')['tables'];rings=get('rings');lille=get('index')
    summaries={}
    for c,n,m in [('345',47,47),('355',58,58),('445',61,60),('455',76,73)]:
        mark='×'.join(c)+':'+str(n)
        need(mark in get(c)[0] and mark in lille[c][0],'Lille')
        need(any(' , '.join(c) in r and r.endswith(' '+str(n)) for t in alpha for r in t),'AlphaEvolve')
        need(any(' , '.join(c) in r and re.search(r'\b'+str(m)+r'\b',r) for t in arai for r in t),'Arai')
        need(any('x'.join(c) in r and r.count(str(n))>=3 for r in rings),'ZT/Z/Q')
        summaries[c]={'Lille_AlphaEvolve_Perminov':n,'Arai_F2':m}
    return summaries

def read(folder,name):
    return json.loads((folder/(name+'.json')).read_text())

def session(folder):
    if folder.parent.name=='out':return private(folder)
    info=read(folder,'sessions')
    need(info['name']==folder.name and not info['keep'] and not info['session_named_after'],'residual session')
    need(info['exit']==0 and (folder/'ok.txt').exists() and info['terminated'],'job not successful or not released')
    return {'run':folder.name,'account':info['account'],'terminated':True,'own_named_after':False,'before':info['before'],'after':info['after']}

def payload_check(folder):
    from ship import FILES
    package,stage,wrapper=job(folder).read_text().split('\n',2)
    need(stage=="stage='audit'" and wrapper==(HERE/'cloud.py').read_text(),'wrong worker')
    data=json.loads(zlib.decompress(base64.b64decode(ast.literal_eval(package.removeprefix('payload=')),validate=True)))
    required={k:HERE/k for k in FILES+['orbit.py','block_dual.py','cold_residual.py']}
    required.update({'lille.brent':HERE.parent/'r02/inputs/lille.brent','evaluate.cpp':HERE.parent/'verifier/evaluate.cpp'})
    required.update({p.name:p for p in (HERE.parent/'r00_phase0/witnesses').glob('*.brent')})
    need(set(data)==set(required) and all(data[k]==p.read_text() for k,p in required.items()),'source drift')
    return sorted(required)

def checked_proof(folder):
    log=(folder/'proof.log').read_text()
    need('version 4.36.0,' in log and 'replaying Barrier' in log,'checker version or module')
    proof=(HERE/'Barrier.lean').read_text()
    need(re.findall('^import (.*)$',proof,re.M)==['Init'] and not re.search(r'\b(?:sorry|admit|native_decide|unsafe|axiom|Mathlib)\b',proof),'proof source')
    m=re.search(r"'Barrier.lille' depends on axioms: \[([^\]]*)\]",log)
    need(m is not None and set(m[1].split(', '))<={'propext','Classical.choice','Quot.sound'},'axioms')
    return dict(version='4.36.0',imports=['Init'],theorem='Barrier.lille',axioms=m[1].split(', '),leanchecker=True,
                scope='Conditional block counting, not concrete matrix or graph verification')

def replay(folder):
    reference=[HERE/'trial'/k for k in ['walk.log','levels.txt','states.txt','universe.txt','bridges.txt']]+list((HERE/'witnesses').glob('*.brent'))
    expected={p.name:hashlib.blake2b(p.read_bytes(),digest_size=32).hexdigest() for p in reference}
    need(len(expected)==15 and read(folder,'replay')==expected,'non-identical replay')
    return sorted(expected)

def seal(name):
    limits()
    folder=locate(name,'audit')
    report=dict(round='r03_pi',auto_submit=False,mode='independent cloud cold rebuild',all_passed=False,
        protected_before=baseline(),sources=sources(),job=session(folder),artifacts=str(folder.relative_to(HERE)))
    need((folder/'ok.txt').read_text().strip()=='PASS audit','incomplete worker')
    need((HERE/'trial'/'levels.txt').read_text()==(folder/'dual_levels.txt').read_text(),'dual tree')
    report['whitelist_verified']=payload_check(folder)
    report['byte_identical']=replay(folder)
    prior=HERE/'cloud'/'s11r03-trial-1227183904'
    need(not read(prior,'sessions')['session_named_after'] and 'Session terminated' in (prior/'transport.log').read_text(),'first trial release')
    same=['brent.json','component.json','crossing.json','separation.json','gaps.txt','dual_levels.txt','replay.json']
    need(all((prior/p).read_bytes()==(folder/p).read_bytes() for p in same),'cross-VM drift')
    report['cross_vm_equal']=same
    report['first_cloud_trial']={'lean':'failed: empty-list sum lemma missing','session_terminated':True,'path':'cloud/'+prior.name}
    report['regression']=read(folder,'brent')
    need(len(report['regression'])==20,'public and new schemes')
    for key in ['component','separation','crossing','cuts_checked','destructive']:
        report[key]=read(folder,key)
    need(report['component']['two_counters_equal'] and report['component']['component']==5184,'graph')
    need(len(set(report['destructive']))>=6,'controls')
    cuts=read(folder,'cuts')
    need(len(cuts)==357 and len({tuple(c['S']) for c in cuts})==357,'cut list')
    need({tuple(c['S']) for c in cuts}=={tuple(map(int,r.split())) for r in (folder/'gaps.txt').read_text().splitlines()},'cut support set')
    need(report['cuts_checked']['mutants_rejected']==357 and sum(report['cuts_checked']['exact'].values())==357,'gap certificates')
    dual=read(folder,'block_dual')
    need(dual['mutations_rejected']==len(dual['dual'])==51 and sum(dual['weights'])==58,'budget certificates')
    report['block_farkas']=dict(verified=51,mutations=51)
    orbit=read(folder,'orbits');need(orbit['positive_recoveries']==6,'orbit positive recovery')
    report['binary_orbits']={k:v for k,v in orbit.items() if k!='representatives'}
    report['formal']=checked_proof(folder)
    report['protected_after']=baseline()
    report['residual_children']=Path('/proc/thread-self/children').read_text().split()
    report['kmb_files']=len(list(HERE.rglob('*.kmb')))
    need(report['protected_before']==report['protected_after']==287 and not report['residual_children'] and not report['kmb_files'],'hygiene')
    latest=sorted((HERE/'cloud').glob('*-sessions.json'))[-1]
    need(json.loads(latest.read_text())['named_s11']==[],'named Colab assignment remains')
    report['resources']={'solver':'cloud CPU only after policy change','session_check':latest.name,'cores':1,'as_limit':3221225472,'keep':False,'paid_api_calls':0}
    report['scope']='Lille 355 pair-envelope lower bounds, F2 flip component and local exchanges. No global rank bound or record.'
    report['sealed_utc']=dt.datetime.now(dt.UTC).isoformat()
    report['all_passed']=True
    dest=HERE/'lead_audit';dest.mkdir(exist_ok=True)
    target=dest/'audit_r03_pi.json'
    if target.exists(): target=dest/(name+'.json')
    with target.open('x') as f: json.dump(report,f,indent=2,ensure_ascii=False); f.write('\n')
    print(target.relative_to(HERE),'all_passed=true')

if __name__=='__main__':seal(sys.argv[1])
