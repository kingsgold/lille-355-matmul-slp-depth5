"""Move the outgoing edges of W-register 94 past a cancellation.
Register numbers on the right are from r06. Unchanged formulas are retained.
"""
import json
from pathlib import Path

BASE=Path('../r06_codex/results/integer')

def change(p,edits):
    q={'n':p['n'],'ops':[]}
    keys={i:i for i in range(1,p['n']+1)}
    def get(x):
        if x<0: return -get(-x)
        if x not in keys:
            a,b=edits.get(x,p['ops'][x-p['n']-1])
            pair=[get(a),get(b)]
            q['ops'].append(pair)
            keys[x]=p['n']+len(q['ops'])
        return keys[x]
    q['outputs']=list(map(get,p['outputs']))
    return q

def synth():
    u,v,w=json.loads(BASE.with_suffix('.json').read_text())['programs']
    # r95 and r98 become the independent partial sums for outputs 7 and 9.
    # r96 + r65 gives the new r97. r114..r117 regroup the fourth output.
    edits={95:[94,-44],96:[31,-75],97:[96,65],98:[94,-83],
           114:[50,44],115:[114,-63],116:[115,97],117:[104,116],
           127:[95,126],132:[97,98]}
    return [u,v,change(w,edits)]

def save(programs,path):
    doc=dict(programs=programs,counts=[len(p['ops']) for p in programs])
    path.with_suffix('.json').write_text(json.dumps(doc)+'\n')
    path.with_suffix('.brent').write_bytes(BASE.with_suffix('.brent').read_bytes())

if __name__=='__main__':
    save(synth(),Path('results/integer'))
