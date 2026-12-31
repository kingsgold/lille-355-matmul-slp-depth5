"""Local file-only provenance checks for private Kaggle downloads."""
from pathlib import Path
from guard import HERE,need
import json,ast,re


def locate(name,stage):
    if re.fullmatch(r's11r03-'+stage+r'-\d+',name):return HERE/'cloud'/name
    need(re.fullmatch(r'kg-[a-z]+-\d{16}',name),'invalid local receipt label')
    return HERE/'cloud'/name/'out'/stage

def job(folder):
    return folder.parent.parent/folder.name/'job.py' if folder.parent.name=='out' else folder/'job.py'

def private(folder):
    parent=folder.parent.parent
    tag=(HERE/'kaggle-slug.txt').read_text().strip()
    data=json.loads((parent/'config.json').read_text());pre=data['preflight']
    need(data['private'] and not data['auto_submit'] and data['slug']==tag and pre['quota_ok'] and pre['mine_checked'],'private preflight')
    need(data['accelerator']=='cpu' and data['run_id']==parent.name,'private run mismatch')
    need(json.loads((parent/'exit.json').read_text())['returncode']==0,'runner status')
    need(json.loads((folder/'return.json').read_text())=={'code':0,'stage':folder.name},'worker status')
    need((folder/'ok.txt').read_text().strip()=='PASS '+folder.name,'stage marker')
    head,script=(parent/(tag+'.py')).read_text().split('\n',1)
    need(script==(HERE/'kernel.py').read_text(),'wrapper mismatch')
    payload=ast.literal_eval(job(folder).read_text().splitlines()[0].removeprefix('payload='))
    need(ast.literal_eval(head.removeprefix('inputs='))[folder.name]==payload,'package mismatch')
    return dict(platform='Kaggle CPU',private=True,stage=folder.name,slug=tag,run=parent.name,worker_exit=0,auto_submit=False)
