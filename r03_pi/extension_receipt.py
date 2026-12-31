"""Receive only; full solving and independent exact replay stay on the private cloud worker."""
import ast,base64,datetime,json,sys,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,SEEDS,baseline,limits,need
from audit import session,read
from receipt import locate,job

def seal(name,stage):
    limits();need(stage in ['extend','bounds'],'stage');folder=locate(name,stage)
    k={'extend':8,'bounds':9}[stage]
    prev=HERE/'lead_audit'/('audit_r03_pi.json' if k==8 else 'audit_k8.json')
    need(json.loads(prev.read_text())['all_passed'] is True,'prior gate')
    package,control,wrapper=job(folder).read_text().split('\n',2)
    need(control=='stage='+repr(stage) and wrapper==(HERE/'cloud.py').read_text(),'wrapper')
    files=json.loads(zlib.decompress(base64.b64decode(ast.literal_eval(package.removeprefix('payload=')),validate=True)))
    expected={k:(HERE/k).read_text() for k in ['guard.py','exterior.py','slices.py','graph.cpp','residual.py','cold_residual.py','replay.py','row.cpp','column.cpp','cuts.cpp']}
    expected.update({'worker.py':(HERE/'extend_worker.py').read_text(),'lille.brent':SEEDS[3].read_text()})
    expected['cold_residual.py']=expected['cold_residual.py'].replace('k in [6,7]','k in [8,9]')
    if stage=='bounds':
        expected.update({k:(HERE/k).read_text() for k in ('quotient9.cpp','verify9.cpp')})
        expected['worker.py']=(HERE/'nine_worker.py').read_text()
    need(files==expected,'source drift')
    result=read(folder,'k'+str(k))
    need(result['same_tree'] and result['k']==k and len(result['nodes'])==k+1,'tree agreement')
    need(result['nodes'][-1]==sum(result['counts'].values())==sum(result['stage1_H_F_pending']),'coverage')
    need(result['controls']>=5 and result['all_certified'] and not result['failed_examples'],'open subsets')
    for lab in ['cuts','row']:
        p=folder/f'{k}.{lab}.data.txt'
        need(p.stat().st_size>10,'empty archive')
    need(baseline()==287 and not Path('/proc/thread-self/children').read_text().split(),'guard')
    result.update(job=session(folder),artifacts=str(folder.relative_to(HERE)),all_passed=True,auto_submit=False,
        scope='one-step replacement from the specified binary component only',sealed=datetime.datetime.now(datetime.timezone.utc).isoformat())
    dest=HERE/'lead_audit'/f'audit_k{k}.json'
    if dest.exists():dest=dest.with_name(name+f'-k{k}.json')
    with dest.open('x') as file:json.dump(result,file,indent=2);file.write('\n')
    print(dest.name,'all_passed=true',flush=True)
    # Older dispatchers cached a pre-reservation account list. Stop at the signed k8 boundary,
    # after release, and require a fresh 20108-only invocation for the long k9 sweep.
    if stage=='extend' and Path(sys.argv[0]).name=='dispatch.py' and 'bounds' in sys.argv[1:]:
        print('k8 gate signed; schedule bounds separately on 20108',flush=True)
        raise SystemExit(0)

if __name__=='__main__': seal(*sys.argv[1:])
