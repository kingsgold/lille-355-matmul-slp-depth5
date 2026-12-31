from pathlib import Path
p=Path('cold.py')
s=p.read_text().replace('return max(d),end','return max(d),end,[d[abs(k)] for k in p["outputs"]]')
for label in ['u','v','w']:
    s=s.replace(f'd{label},t{label}=stage',f'd{label},t{label},l{label}=stage')
s=s.replace('output_arrivals=tw,reverse_depth_checked=True','output_arrivals=tw,output_layer_depths=lw,reverse_depth_checked=True')
p.write_text(s)
p=Path('audit.py')
s=p.read_text().replace("    neg=controls()", """    before=hist['r06_integer']
    need(result['output_arrivals']==before['output_arrivals'],'changed per-output arrivals')
    deltas=[old-new for old,new in zip(before['output_layer_depths'],result['output_layer_depths'],strict=True)]
    need(deltas==[int(i in (4,9)) for i in range(1,16)],'per-output layer depths')
    need(result['amplification']==before['amplification'],'changed amplification')
    need(read_inputs(TARGET)==read_inputs(SOURCE),'changed inputs')
    neg=controls()""").replace('def audit():',"""def read_inputs(stem):
    return C['read_doc'](stem.with_suffix('.json'))['programs'][:2]

def audit():""").replace("    need(all(i<=j for i,j in zip(result['output_arrivals'],hist['r06_integer']['output_arrivals'],strict=True)),'arrival regression')\n","")
p.write_text(s)
