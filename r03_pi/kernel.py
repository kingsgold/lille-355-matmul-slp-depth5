# Kaggle CPU transport. No access to project paths; only explicit embedded source strings.
import base64,json,os,shutil,subprocess,sys,zlib
from pathlib import Path

base=Path('/kaggle/working')
if Path.cwd()!=base:raise SystemExit('Kaggle kernel only')
for stage,payload in inputs.items():
    if stage=='bounds' and 'extend' in inputs:
        earlier=base/'extend/k8.json'
        if not earlier.exists() or json.loads(earlier.read_text()).get('all_certified') is not True:
            print('S11 skip bounds: missing k8 certificate',flush=True)
            continue
    work=Path('/kaggle/temp')/stage/'s11_r03';work.mkdir(parents=True,exist_ok=False)
    out=base/stage;out.mkdir()
    for name,source in json.loads(zlib.decompress(base64.b64decode(payload))).items():
        if name!=Path(name).name:raise ValueError(name)
        (work/name).write_text(source)
    env=dict(os.environ,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',LEAN_NUM_THREADS='1',LEAN_STACK_SIZE_KB='65536',PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(work))
    print('S11 start',stage,flush=True)
    with (out/'worker.log').open('w') as log:
        proc=subprocess.run([sys.executable,'-IBu','worker.py',stage],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT)
    if (work/'deliver').is_dir():
        for f in (work/'deliver').iterdir():
            if f.is_file():shutil.copyfile(f,out/f.name)
    (out/'return.json').write_text(json.dumps({'code':proc.returncode,'stage':stage}))
    print('S11 finished',stage,proc.returncode,flush=True)
