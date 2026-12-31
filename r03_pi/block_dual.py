"""Integral Farkas witnesses for the relaxed local block budgets, including the exceptional pencil."""
from fractions import Fraction


def system(weights,tag):
    # Write all constraints as ax >= b. Variables are local costs x_i and a pooled exceptional cost e.
    n=len(weights)
    for i,w in enumerate(weights):
        yield [int(i==j) for j in range(n)]+[int(i==tag)],w
    yield [0]*n+[1],0
    yield [-1]*(n+1),-57


def replay(weights,tag,y):
    constraints=list(system(weights,tag))
    if len(y)!=len(constraints) or not all(type(c) is int and c>=0 for c in y):return False
    columns=zip(*(row for row,b in constraints))
    if any(sum(w*a for w,a in zip(y,col)) for col in columns):return False
    return sum(Fraction(b)*w for w,(_,b) in zip(y,constraints))>0


def certificate(parts):
    weights=list(map(len,parts))
    rows=[]
    for tag in range(-1,len(parts)):
        y=[1]*len(parts)+[int(tag==-1),1]
        if not replay(weights,tag,y) or replay(weights,tag,y[:-1]+[0]):raise ValueError('Farkas test failed')
        rows.append([tag,y])
    return {'weights':weights,'dual':rows,'mutations_rejected':len(rows)}
