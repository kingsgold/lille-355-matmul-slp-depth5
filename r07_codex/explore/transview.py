from mirror import *
def calc(p,t):
    n=p['n']
    fan=[[] for x in range(n+1+len(p['ops']))]
    for i,k in enumerate(p['outputs']):
        fan[abs(k)].append(('m'+str(i+1),t[i]))
    for k in range(len(fan)-1,0,-1):
        hot=sum(1<<d for _,d in fan[k])
        val=(hot-1).bit_length()
        if k<=n or len(fan[k])>1:
            print('%2d: %d->%d'%(k,hot,val),*('%s(%d)'%(s,d) for s,d in fan[k]))
        if k>n:
            for i in p['ops'][k-n-1]:
                fan[abs(i)].append((str(k),val))
if __name__=='__main__':
    u,v,w=start()
    a=level(reverse(w))
    b=level(v)
    t=list(map(max,a,b))
    print(*zip(range(1,59),a,b))
    calc(u,t)
