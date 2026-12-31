"""Private Kaggle launch. Only allowlisted public matrix arithmetic; no environment data in script."""
import ast,datetime,fcntl,json,os,random,re,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ship import HERE,prepare
from preflight import kaggle

def push(cmd,folder,tag):
    env=dict(os.environ,TMPDIR=str(folder))
    with (folder/'transport.log').open('x') as log:
        for attempt,cooldown in enumerate([0,90,180,300]):
            jitter=random.SystemRandom().randint(30,90)
            slot=os.environ.get('S11_NOT_BEFORE','') if attempt==0 else ''
            reservation=0
            if slot:
                when=datetime.datetime.strptime(slot,'%Y-%m-%dT%H:%MZ').replace(tzinfo=datetime.timezone.utc)
                reservation=max(0,when.timestamp()-time.time()-30)
                if reservation>900:raise ValueError('slot more than 15 minutes away')
            print('slot',attempt,'backoff',cooldown,'jitter',jitter,'not_before',slot,file=log,flush=True)
            # Operator-mandated pacing inside the detached submission worker, never a status poll.
            time.sleep(reservation+cooldown+jitter)
            save_limit=False; accepted=False
            p=subprocess.Popen(cmd,cwd=folder,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,errors='replace')
            for line in p.stdout:
                if re.search(r'(?i)(?:savekernel|/kernels/push)',line) and '429' in line:save_limit=True
                if re.search(r'(?i)successfully pushed|queued|version \d+|running|submitted|download|/kernels/status',line):accepted=True
                if re.search(r'(?i)token|auth|secret|bearer|private key|credential|@|eyJ[A-Za-z0-9_]{20,}',line) or len(line)>430:continue
                s=re.sub(r'https?://\S+','[private]',line).strip()
                s=re.sub(r'[\w.-]+/'+re.escape(tag),tag,s)
                s=re.sub(r'/tmp/\S+','[temp]',s)
                print(s,file=log,flush=True)
                if re.search('(?i)error|failed|complete|started|limit|status code|unavailable',s):print(s,flush=True)
            status=p.wait()
            if not status or accepted or not save_limit:return status
    return status

def submit(stages,limit):
    if not set(stages)<={'audit','frame','lean','extend','bounds','smooth','diagonal'} or len(set(stages))!=len(stages):raise ValueError('stages')
    if not 300<=limit<=21600:raise ValueError('timeout')
    slug_file=HERE/'kaggle-slug.txt'
    tag=slug_file.read_text().strip()
    if not re.fullmatch(r's11-[a-z0-9-]+',tag):raise ValueError('bad fixed slug')
    # The fixed slug file is a mutex too. A local run ID is never used as a kernel slug.
    with_slug=slug_file.open('r');fcntl.flock(with_slug,fcntl.LOCK_EX|fcntl.LOCK_NB)
    run_id='kg-'+stages[0]+'-'+datetime.datetime.now(datetime.timezone.utc).strftime('%m%d%H%M%S%f')
    folder=HERE/'cloud'/run_id;folder.mkdir();inputs={}
    for stage in stages:
        d=folder/stage;d.mkdir()
        script=prepare(d,stage)
        inputs[stage]=ast.literal_eval(script.read_text().splitlines()[0].removeprefix('payload='))
    main=folder/(tag+'.py');main.write_text('inputs='+repr(inputs)+'\n'+(HERE/'kernel.py').read_text())
    check=kaggle()
    cfg=dict(slug=tag,run_id=run_id,private=True,accelerator='cpu',stages=stages,timeout=limit,auto_submit=False,preflight=check)
    (folder/'config.json').write_text(json.dumps(cfg,indent=2)+'\n')
    print('S11 private CPU',run_id,stages,flush=True)
    options=['--internet'] if {'audit','lean'}&set(stages) else ['--no-internet']
    cmd=['kaggle-wrap','run','--accelerator','cpu','--slug',tag,'--wait','--timeout',str(limit),'--poll-interval','25','--output-dir',str(folder/'out'),*options,str(main)]
    status=push(cmd,folder,tag)
    (folder/'exit.json').write_text(json.dumps({'returncode':status})+'\n')
    if status:raise SystemExit('Kaggle runner failure: '+run_id)
    failed=[]
    for stage in stages:
        out=folder/'out'/stage
        if not (out/'ok.txt').is_file():failed.append(stage)
    if failed:raise SystemExit('inspect '+run_id+': '+str(failed))
    print('recovered',run_id,flush=True)

if __name__=='__main__':submit(sys.argv[2:],int(sys.argv[1]))
