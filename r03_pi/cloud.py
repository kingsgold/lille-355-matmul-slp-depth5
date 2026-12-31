# Only executed on a fresh Colab CPU runtime. `payload` and `stage` are supplied by ship.py.
import base64,json,os,subprocess,sys,zlib
from pathlib import Path
work=Path.cwd()/'s11_r03'
work.mkdir(exist_ok=False)
for name,source in json.loads(zlib.decompress(base64.b64decode(payload))).items():
    assert Path(name).name==name
    (work/name).write_text(source)
print('S11 worker starting',stage,flush=True)
env=dict(os.environ,OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',LEAN_NUM_THREADS='1',LEAN_STACK_SIZE_KB='65536',PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(work))
ret=subprocess.call([sys.executable,'-IBu','worker.py',stage],cwd=work,env=env)
result={f.name:f.read_text() for f in (work/'deliver').iterdir() if f.is_file()}
serial=base64.b64encode(zlib.compress(json.dumps(result).encode(),9)).decode()
for off in range(0,len(serial),600):
    print('RES:%d:%s'%(off//600,serial[off:off+600]),flush=True)
print('S11 worker exit',ret,'packets',(len(serial)+599)//600,flush=True)
