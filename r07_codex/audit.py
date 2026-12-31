"""Cold audit. Executed in isolation with no search imports and no external packages."""
import copy
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
C=runpy.run_path('cold.py')
P=runpy.run_path('protect.py')
S=runpy.run_path('scalar.py')
need=C['need']
REPORT=Path('lead_audit/audit_r07_codex.json')
SOURCE=Path('../r06_codex/results/integer')
TARGET=Path('results/integer')

def cmd(argv,want):
    out=subprocess.run(argv,check=True,capture_output=True,text=True)
    need(out.stdout.strip()==want and not out.stderr,'unexpected verifier output')
    return want

def run_check(exe,stem,d):
    info=C['measure'](stem,d)
    path=str(stem)+'.brent'
    args=[path,'3','5','5','58','Z' if d==1 else 'Q']
    info['repo_python']=cmd([sys.executable,'-IB','../verifier/verify_brent.py',*args],'OK 5625')
    info['cold_cpp']=cmd([exe,*args],f'OK 5625 {2 if d==6 else 1}')
    if d==1:
        cmd([sys.executable,'-IB','scalar.py',str(stem)+'.json'],'OK 375')
        info['unit_pairs']=375
    return info

def qualify(m):
    need(m['products']==58 and m['D']==1 and m['gamma']=='107','scheme')
    need(m['counts']==[48,65,95] and m['additions']==208,'cost')
    need(m['depths']==[5,5,5] and m['max_layer']==5,'layer cap')
    need(m['full_path_additions']<=9,'path cap')

def controls():
    data=TARGET.with_suffix('.brent').read_text()
    terms=C['decode'](data,1)
    doc=C['read_doc'](TARGET.with_suffix('.json'))
    verdict={}
    def reject(label,reason,action):
        try:
            action()
        except (ValueError,ArithmeticError) as exc:
            need(str(exc)==reason,'unexpected failure '+label+' '+str(exc))
            verdict[label]=reason
        else:
            raise RuntimeError('accepted '+label)
    reject('drop term','rank',lambda:C['decode']('\n'.join(data.splitlines()[:-1]),1))
    reject('wrong dimensions','header',lambda:C['decode'](data.replace('3 5 5','5 3 5',1),1))
    reject('fractional coefficient','coefficient',lambda:C['decode'](data.replace(' 1 ',' 1/2 ',1),1))
    for j in range(3):
        bad=copy.deepcopy(terms)
        bad[0][j]=tuple(-v for v in bad[0][j])
        reject('negate term 1 '+ 'UVW'[j],'Brent',lambda:C['contract'](bad,1))
    wrong=copy.deepcopy(terms)
    wrong[0][1],wrong[1][1]=wrong[1][1],wrong[0][1]
    reject('swap V factors','Brent',lambda:C['contract'](wrong,1))
    def trial(label,reason,mutate,stage=0,scalar=False):
        prog=copy.deepcopy(doc)
        mutate(prog['programs'][stage])
        reject(label,reason,lambda:C['circuit'](terms,prog))
        if scalar:
            reject('execute '+label,'unit product',lambda:S['test'](prog))
    for stage in range(3):
        trial('reverse sign '+'UVW'[stage],'linear map',
              lambda p:p['outputs'].__setitem__(0,-p['outputs'][0]),stage,True)
    for label,idx in [('zero',0),('forward',16),('negative forward',-16),('boolean',True),('floating',1.0)]:
        trial(label,'reference',lambda p:p['ops'][0].__setitem__(0,idx))
    trial('ternary','binary',lambda p:p['ops'][0].append(1))
    bad=copy.deepcopy(doc)
    bad['counts'][2]-=1
    reject('undercount','billing',lambda:C['circuit'](terms,bad))
    bad=copy.deepcopy(doc)
    bad['counts'][2]+=1
    bad['programs'][2]['ops'].append([1,-1])
    reject('dead sum','unused',lambda:C['circuit'](terms,bad))
    reject('r06 as proposed improvement','layer cap',lambda:qualify(C['measure'](SOURCE)))
    reject('wrong LCM','denominator',lambda:C['decode'](Path('../r04_codex/results/D2.brent').read_text(),6))
    need(len(verdict)>=3,'control coverage')
    return verdict

def read_inputs(stem):
    return C['read_doc'](stem.with_suffix('.json'))['programs'][:2]

def audit():
    count=P['check']()
    need(os.sched_getaffinity(0)=={0} and os.environ['OMP_NUM_THREADS']=='1','one CPU')
    need(sys.flags.isolated and sys.dont_write_bytecode,'isolation')
    need(TARGET.with_suffix('.brent').read_bytes()==SOURCE.with_suffix('.brent').read_bytes(),'changed decomposition')
    # Fresh compiler output stays inside this round, including compiler intermediates.
    sub=Path(tempfile.mkdtemp(dir=ROOT/'work',prefix='audit-'))
    exe=sub/'evaluate'
    subprocess.run(['g++','-std=c++17','-O1','../verifier/evaluate.cpp','-o',exe],check=True)
    hist={}
    for round_,name,d,amp,bill,layer,path in [
          (4,'original',1,'107',211,7,12),(4,'integer',1,'107',210,7,12),
          (4,'D2',2,'63',None,None,None),(4,'D6',6,'61',None,None,None),
          (5,'integer',1,'107',208,9,12),(6,'integer',1,'107',208,6,9)]:
        stem=Path(f'../r{round_:02}_codex/results/{name}')
        m=run_check(exe,stem,d)
        need([m.get(k) for k in ['gamma','additions','max_layer','full_path_additions']]==[amp,bill,layer,path],'history')
        hist[f'r0{round_}_{name}']=m
    result=run_check(exe,TARGET,1)
    qualify(result)
    before=hist['r06_integer']
    need(result['output_arrivals']==before['output_arrivals'],'changed per-output arrivals')
    deltas=[old-new for old,new in zip(before['output_layer_depths'],result['output_layer_depths'],strict=True)]
    need(deltas==[int(i in (4,9)) for i in range(1,16)],'per-output layer depths')
    need(result['amplification']==before['amplification'],'changed amplification')
    need(read_inputs(TARGET)==read_inputs(SOURCE),'changed inputs')
    neg=controls()
    bound,tests=runpy.run_path('boundary.py')['verify'](exe,sub,TARGET.with_suffix('.brent'))
    neg.update(tests)
    need(count==P['check'](),'inventory')
    return dict(all_passed=True,auto_submit=False,cloud_jobs=0,cpu_affinity=[0],protected_files=count,
        protected_before_after=True,scope='explicit signed binary SLP for <3,5,5>, rank at most 58',
        identical_r06_terms=True,output_lower_bound=bound,history=hist,result=result,negative_controls=neg,
        controls_rejected=len(neg),cold_replay='isolated stdlib, exact coefficients, DAG and backward delays, unit matrices, repository Python and fresh C++')

if __name__=='__main__':
    try:
        rec=audit()
    except Exception as e:
        REPORT.write_text(json.dumps(dict(all_passed=False,error=type(e).__name__))+'\n')
        raise
    REPORT.write_text(json.dumps(rec,indent=2)+'\n')
    print('all_passed',rec['all_passed'],'history',len(rec['history']),'controls',rec['controls_rejected'],'protected',rec['protected_files'],'result',rec['result'])
