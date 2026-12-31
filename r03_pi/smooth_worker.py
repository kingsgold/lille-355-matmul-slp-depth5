"""Cloud-only bounded-grid search, high-precision fixed gauge and cold exact repayment."""
import os,sys,subprocess,json,traceback,resource,math
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).resolve().parent
if root.name!='s11_r03':raise SystemExit('cloud only')
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(10)
resource.setrlimit(resource.RLIMIT_AS,(3221225472,3221225472));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sys.path.insert(0,str(root))
from guard import need,parse,check,limits
out=root/'deliver'

def command(argv):
    p=subprocess.run(list(map(str,argv)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=330)
    if p.returncode:
        (out/'diagnostic.log').write_text(p.stdout[-2100:]);raise RuntimeError(str(argv[0])+' failed')
    return p.stdout

def verify():
    from verify_stability import gamma,encode
    from check_diagonal import transform,dual
    raw=parse((root/'lille.brent').read_text());check(raw);terms=raw[2]
    need(all(abs(x)<=1 for t in terms for v in t for x in v),'input is not ternary')
    rec={'negative':[],'schemes':{}}
    def witness(k,t):
        p=out/(k+'.brent.txt');p.write_text(encode(t,'Q'))
        need(check(parse(p.read_text()))==5625,'exact identity')
        log=command([root/'evaluate',p,'3','5','5','58','Q'])
        need(log.startswith('OK 5625 '),'C++ replay')
        den=math.lcm(*(x.denominator for term in t for v in term for x in v))
        rec['schemes'][k]=dict(gamma=str(max(gamma(t))),den=str(den),unit=log.strip(),height=str(max(abs(int(x*den)) for term in t for v in term for x in v)))
        return den
    for d in [2,6]:
        key='D'+str(d)
        rows=(out/(key+'.txt')).read_text().splitlines();profile=list(map(int,rows[0].split()))
        need(profile==list(map(int,command([root/'smooth_check',d]).split())),'independent enumeration')
        x,y,z=[list(map(int,s.split())) for s in rows[1:]]
        a,b,c,leaves,best,hits=profile
        need((a,b,c)==((7,31,31) if d==2 else (49,961,961)) and a*b*c==leaves and hits>0,'tree counts')
        need(list(map(len,[x,y,z]))==[3,5,5] and all(d%i==0 for i in x+y+z) and all(math.gcd(*r)==1 for r in [x,y,z]),'outside grid')
        # Unlike normalizing each first coordinate to one, these direct ratios retain denominator D.
        t=[]
        for A,B,W in terms:
            def divrow(v,l,r):return [F(e*l[i//5],r[i%5]) for i,e in enumerate(v)]
            t.append([divrow(A,x,y),divrow(B,y,z),[F(e*z[i%5],x[i//5]) for i,e in enumerate(W)]])
        den=witness(key,t);need(d%den==0 and max(gamma(t))==F(best,d**3),'cost mismatch')
        rec[key]=dict(profile=profile,ratio=[x,y,z])
        if max(gamma(t))!=F(best-1,d**3):rec['negative'].append('false numerator '+key)
    c=json.loads((out/'tight.json').read_text())
    t=transform(terms,[F(v,c['unit']) for v in c['v']]);witness('tight',t)
    lo=dual(t,c);hi=max(gamma(t))
    need(0<=hi-lo<F(1,10**11),'insufficient tightness')
    others=json.loads((root/'other.json').read_text());need(len(others)==11 and hi<min(map(F,others)),'other frames')
    for key,v in [('mix',[0]*15),('lower',str(lo-1)),('factor','0')]:
        try:dual(t,{**c,key:v})
        except ValueError:rec['negative'].append('dual '+key)
        else:raise ValueError('false certificate')
    rec['lower']=str(lo);rec['gap']=str(hi-lo)
    need(len(rec['negative'])==5,'negative count')
    (out/'checked.json').write_text(json.dumps(rec,indent=2)+'\n')

def main():
    limits();out.mkdir()
    for name in ['smooth','smooth_check','evaluate']:
        command(['g++','-std=c++20','-Wall','-Wextra','-Werror','-O1' if name=='evaluate' else '-O3',name+'.cpp','-o',name])
    for d in [2,6]:(out/f'D{d}.txt').write_text(command([root/'smooth',d]))
    import tight
    tight.run(root,out)
    command([sys.executable,'-IB','worker.py','verify'])
    (out/'ok.txt').write_text('PASS smooth\n')
if sys.argv[1]=='verify':verify()
else:
    try:main()
    except Exception:
        (out/'exception.log').write_text(traceback.format_exc()[-2250:]);sys.exit(1)
