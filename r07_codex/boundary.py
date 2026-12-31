"""Independent finite checks used in LOWER.md, including negative controls."""
import subprocess
import sys
import runpy
from pathlib import Path

def verify(exe,folder,target):
    labels=['tables','depth','leaves','primitive','tautology','anchor','adjacent','exception']
    expected=dict(zip(labels,(50,7,186250,177988,1320,150,192,4)))
    versions={}
    stages=[]
    for src in ('incidence','radix'):
        dst=folder/src
        subprocess.run(['g++','-std=c++17','-O1',src+'.cpp','-o',dst],check=True)
        stages.append(dst)
        result=subprocess.run([dst,target],check=True,capture_output=True,text=True)
        record=result.stdout.split()
        if len(record)!=9 or record[0]!='OK' or result.stderr or dict(zip(labels,map(int,record[1:])))!=expected:
            raise RuntimeError('finite table disagreement in '+src)
        versions[src]=True
    if runpy.run_path('cuts.py')['check'](target)!=expected:
        raise RuntimeError('tuple table mismatch')
    versions['tuple']=True
    controls={}
    rows=target.read_text().splitlines()
    for label,i,k in [('path relation',1,0),('support at output 4',50,3),('forbidden ancestor',24,3)]:
        bad=rows.copy()
        prefix,tail=bad[i].rsplit('|',1)
        vec=list(map(int,tail.split()))
        vec[k]=(-vec[k] if i==1 else 1-vec[k])
        bad[i]=prefix+'| '+' '.join(map(str,vec))
        file=folder/('wrong'+str(i)+'.brent')
        file.write_text('\n'.join(bad)+'\n')
        for prog in stages:
            c=subprocess.run([prog,file],text=True,capture_output=True)
            if c.returncode!=1 or c.stderr.strip() not in ('incidence test failed','radix mismatch'):
                raise RuntimeError('accepted corrupt relation '+label)
            controls[prog.name+' '+label]='rejected'
        if i==1:
            for name,prefix in [('repo_python',[sys.executable,'-IB','../verifier/verify_brent.py']),('cold_cpp',[exe])]:
                c=subprocess.run([*prefix,file,'3','5','5','58','Z'],text=True,capture_output=True)
                if c.returncode!=1 or not c.stderr.startswith('MISMATCH'):
                    raise RuntimeError('missing Brent rejection')
                controls[name+' perturbed W']='MISMATCH'
    return dict(scope='fixed r06 W only, signed binary sums',distinct_nonunit=46,
                min_additions=95,min_depth_at_95=5,finite_relations=expected,
                checked_by=versions,argument='LOWER.md'),controls
