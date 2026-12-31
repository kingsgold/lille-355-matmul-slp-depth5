"""Finite sequential Colab fallback for private Kaggle capacity failures. No background keepalive."""
import json,os,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,need,limits
from ship import main as invoke,inventory
from preflight import sessions,save


def run(stage):
    counts,_,raw=inventory('20108','before')
    need('s11r03-' not in raw,'prior S11 appears active')
    # Only rotate for confirmed allocation failures, never on solver or transport ambiguity.
    choices=['20108']  # 0780 reserved by PM; CPU only on 20108 for the remainder of this wave.
    devices=['CPU']
    if os.environ.get('S11_STANDARD_ONLY')=='1':
        choices=[a for a in choices if counts[a]<3];devices=['CPU']*len(choices)
    for acct,device in zip(choices,devices):
        if counts[acct]>=3:continue
        os.environ.update(S11_HIGH_MEM=str(int(device=='CPU-HM')),S11_TPU='',S11_GPU=device if device not in ('CPU-HM','CPU') else '')
        prior=set((HERE/'cloud').glob('s11r03-'+stage+'-*'))
        try:return invoke(stage,acct)
        except SystemExit:
            folder,=set((HERE/'cloud').glob('s11r03-'+stage+'-*'))-prior
            rec=json.loads((folder/'sessions.json').read_text())
            if rec.get('assigned') or rec.get('session_named_after') or not rec.get('unavailable'):raise
            print('S11 unavailable, not assigned',acct,device,flush=True)
    raise SystemExit('all eligible allocation requests unavailable')

if __name__=='__main__':
    limits()
    for stage in sys.argv[1:]:
        need(stage in ('audit','frame','extend','bounds','lean','diagonal','smooth'),'stage')
        if stage=='bounds':
            need(json.loads((HERE/'lead_audit/audit_k8.json').read_text())['all_passed'],'k8 gate')
        if stage=='extend':
            need(json.loads((HERE/'lead_audit/audit_r03_pi.json').read_text())['all_passed'],'main gate')
        out=run(stage)
        state=sessions();save('sessions',state);need(not state['named_s11'],'postflight')
        if stage=='audit':
            from audit import seal
            seal(out.name)
        if stage=='smooth':
            from smooth_receipt import seal
            seal(out.name)
        if stage=='diagonal':
            from diagonal_receipt import seal
            seal(out.name)
        if stage=='frame':
            from frame_receipt import seal
            seal(out.name)
        if stage in ('extend','bounds'):
            from extension_receipt import seal
            seal(out.name,stage)
