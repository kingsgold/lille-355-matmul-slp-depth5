"""File-only reconciliation of the Kaggle list and the separate residual closure job."""
from pathlib import Path
import ast,base64,json,lzma,re,sys,zlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import read,session
from receipt import locate,job
from guard import HERE,SEEDS,need,limits,baseline


def source(folder):
    blob,stage,script=job(folder).read_text().split('\n',2)
    expected_stage=folder.name if folder.parent.name=='out' else folder.name.split('-')[1]
    need(stage==f'stage={expected_stage!r}' and script==(HERE/'cloud.py').read_text(),'job payload')
    return json.loads(zlib.decompress(base64.b64decode(ast.literal_eval(blob.removeprefix('payload=')),validate=True)))

def lists(raw):
    k=read(raw,'k9');need(k['same_tree'] and k['k']==9 and not k['all_certified'] and k['controls']==6,'first sweep')
    # Only reconcile stored line numbers and byte records. No search or tensor computation here.
    def unzip(name):return lzma.decompress(base64.b64decode((raw/f'9.{name}.data.txt').read_bytes()))
    cuts=unzip('cuts');rows=unzip('row')
    counts={s.decode():len(re.findall(b'^'+re.escape(s),cuts,re.M)) for s in [b'H',b'F',b'Q']}
    counts['open']=cuts.count(b'?\n')
    need(counts==k['counts'] and rows.count(b'\n')==cuts.count(b'\n')==k['nodes'][-1]==sum(counts.values()),'file lengths')
    # Seek to the 30 unclosed records in the identical row order.
    pos=start=0;pending=[]
    for match in re.finditer(rb'^\?\n',cuts,re.M):
        line_no=cuts.count(b'\n',0,match.start())
        if line_no>start:
            step=line_no-start
            while step:
                pos=rows.index(b'\n',pos)+1;step-=1
        pending.append(list(map(int,rows[pos:rows.index(b'\n',pos)].split())))
        start=line_no
    need(pending==[c['S'] for c in read(raw,'extra9')],'misaligned supports')
    return k,pending

def main(rawname,name):
    limits();raw=locate(rawname,'bounds');closing=locate(name,'planes')
    jobs=[session(raw),session(closing)];need(read(HERE/'lead_audit','audit_k8')['all_passed'],'prior gate')
    core={k:(HERE/k).read_text() for k in ('guard.py','exterior.py','slices.py','cold_residual.py','residual.py','replay.py')}
    core['lille.brent']=SEEDS[3].read_text()
    expect=core|{k:(HERE/k).read_text() for k in ('graph.cpp','row.cpp','column.cpp','cuts.cpp','quotient9.cpp','verify9.cpp')}
    expect['cold_residual.py']=core['cold_residual.py'].replace('k in [6,7]','k in [8,9]')
    expect['worker.py']=(HERE/'nine_worker.py').read_text()
    need(source(raw)==expect,'sweep source drift')
    expect=core|{k:(HERE/k).read_text() for k in ('planes.cpp','plane_check.cpp')}
    expect['worker.py']=(HERE/'planes_worker.py').read_text();expect['extra9.json']=(raw/'extra9.json').read_text()
    need(source(closing)==expect,'closure drift')
    k,labels=lists(raw);p=read(closing,'planes')
    need((closing/'ok.txt').read_text().strip()=='PASS planes' and p['all_excluded'],'unclosed planes')
    need(p['source_labels']==labels and len(labels)==len(p['profiles'])==30 and p['negative']>=3,'coverage')
    need((closing/'planes.txt').read_bytes()==(closing/'plane_check.txt').read_bytes(),'profile drift')
    need(all(x[3]<6 and not x[4] for x in p['profiles']) and all(x[4] for x in p['positive']),'wrong dimensional bound')
    need(baseline()==287 and not Path('/proc/thread-self/children').read_text().split(),'resource guard')
    report=dict(all_passed=True,auto_submit=False,k=9,jobs=jobs,artifacts=[str(f.relative_to(HERE)) for f in (raw,closing)],nodes=k['nodes'],same_tree=True,
        counts={key:n for key,n in k['counts'].items() if key!='open'}|{'planes':len(labels)},pairs=p['pairs'],max_intersection=max(x[3] for x in p['profiles']),
        negative=[k['controls'],p['negative']],positive=len(p['positive']),open=0,scope='binary Lille 355 component, one step only')
    dest=HERE/'lead_audit/audit_k9.json'
    if dest.exists():dest=dest.with_name(name+'.json')
    with dest.open('x') as f:json.dump(report,f,indent=2);f.write('\n')
    print(dest.name,'all_passed=true')
if __name__=='__main__':main(*sys.argv[1:])
