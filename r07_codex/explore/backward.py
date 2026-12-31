from pathlib import Path
import json
from collections import defaultdict
pp=json.loads(Path('../r06_codex/results/integer.json').read_text())['programs']
def reverse(p):
    fan=defaultdict(list)
    regs=defaultdict(list)
    for i,k in enumerate(p['outputs'],1):
        fan[abs(k)].append(('c' if k>0 else '-c')+str(i))
    for i in range(p['n']+len(p['ops']),0,-1):
        if len(fan[i])>1:
            print('%3d ='%i,' + '.join(fan[i]))
        if i>p['n']:
            name='s'+str(i) if len(fan[i])>1 else fan[i][0]
            for x in p['ops'][i-p['n']-1]:
                fan[abs(x)].append(name if x>0 else '-'+name)
reverse(pp[2])
