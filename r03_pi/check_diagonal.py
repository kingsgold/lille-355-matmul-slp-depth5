"""Exact weighted AM-GM certificate on all 3 positive diagonal groups, fixed output. Pure Python."""
from collections import defaultdict
from fractions import Fraction as F
from math import lcm
from pathlib import Path
import json,sys
from guard import need,check,parse
from verify_stability import frame,encode,gamma


def groups(x):
    need(len(x)==10 and min(x)>0,'scales')
    return [F(1)]+x[:2],[F(1)]+x[2:6],[F(1)]+x[6:]

def transform(terms,x):
    u,v,w=groups(x);res=[]
    for a,b,c in terms:
        def entries(t,left,right):return [e*left[i//5]/right[i%5] for i,e in enumerate(t)]
        res.append([entries(a,u,v),entries(b,v,w),[e*w[i%5]/u[i//5] for i,e in enumerate(c)]])
    return res

def dual(scaled,cert):
    mix=cert['mix'];need(len(mix)==15 and all(type(x) is int and x>=0 for x in mix) and sum(mix)>0,'mixture')
    weights=defaultdict(F)
    for a,b,c in scaled:
        for k,z in enumerate(c):
            if not z or not mix[k]:continue
            for i,x in enumerate(a):
                if not x:continue
                for j,y in enumerate(b):
                    if not y:continue
                    powers=[0]*13
                    for plus,minus in ((i//5,k//5),(3+j//5,3+i%5),(8+k%5,8+j%5)):
                        powers[plus]+=1;powers[minus]-=1
                    tag=tuple(powers[1:3]+powers[4:8]+powers[9:13])
                    weights[tag]+=abs(x*y*z)*mix[k]/sum(mix)
    corr={tuple(e):F(delta) for e,delta in cert['adjust']}
    need(len(corr)==len(cert['adjust']) and set(corr)<=set(weights),'unknown exponent')
    lower=F(0);g=[F(0)]*10
    for e,full in weights.items():
        m=F(cert['factor'])*(full+corr.get(e,0))
        need(0<=m<=full,'invalid minorant')
        lower+=m
        for i,v in enumerate(e):g[i]+=m*v
    need(not any(g) and lower==F(cert['lower']),'unbalanced dual')
    return lower

def replay(folder,out):
    frames=json.loads((folder/'frames.json').read_text());cases=json.loads((out/'diagonal.json').read_text())
    need(len(frames)==len(cases)==12,'twelve channels')
    report=[];best={};fail=[]
    for i,(r,c) in enumerate(zip(frames,cases)):
        need(i==c['index'],'index')
        path=folder/r['seed'] if r['seed']=='lille.brent' else folder/'witnesses'/r['seed']
        terms=frame(path,r['reverse'],r['steps'])
        fine=transform(terms,[F(v,10**11) for v in c['v']]);coarse=transform(terms,[F(x) for x in c['compact']]);lo=dual(fine,c)
        row={'index':i,'lower':str(lo)}
        for key,t in [('fine',fine),('compact',coarse)]:
            val=max(gamma(t));need(val>=lo,'inverted interval')
            row[key]=str(val)
            if key not in best or val<best[key][0]:best[key]=val,i,t
        report.append(row)
    witnesses={}
    for key,(value,idx,t) in best.items():
        data=encode(t,'Q');need(check(parse(data))==5625,'Brent')
        (out/(key+'.brent.txt')).write_text(data)
        witnesses[key]=dict(case=idx,gamma=str(value),den=str(lcm(*(z.denominator for r in t for v in r for z in v))))
    _,idx,t=best['fine'];c=cases[idx]
    for key,v in [('mix',[0]*15),('lower',str(F(c['lower'])+1)),('factor','2')]:
        try:dual(t,{**c,key:v})
        except ValueError:fail.append(key)
        else:raise ValueError('escaped mutation')
    upper=best['fine'][0];lower=min(F(r['lower']) for r in report)
    need(lower>0 and upper>=lower,'invalid finite family')
    (out/'diagonal_checked.json').write_text(json.dumps(dict(witnesses=witnesses,intervals=report,lower=str(lower),gap=str(upper-lower),mutants=fail))+'\n')

if __name__=='__main__':replay(Path.cwd(),Path.cwd()/'deliver')
