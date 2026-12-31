"""Independent provenance verifier. Every proportionality is checked over Q."""
from fractions import Fraction as F
from math import prod

def reversal_and_scaling(base, candidate, proof):
    # Reverse the trace cycle. Stored output W is 3x5, not the 5x3 trace factor.
    if proof["src"] != "lille.brent" or not proof["reverse"] or proof["steps"] != []:
        return False
    powers = proof["exps"]
    if len(powers)!=10 or any(type(x)!=int for pair in powers for x in pair):
        return False
    factors = [F(2)**s * F(3)**t for s,t in powers]
    x,y,z = [1]+factors[:2],[1]+factors[2:6],[1]+factors[6:]
    for (a,b,c), observed in zip(base,candidate,strict=True):
        expected = ([c[5*i+j] * x[i] / y[j] for i in range(3) for j in range(5)],
                    [b[5*k+j] * y[j] / z[k] for j in range(5) for k in range(5)],
                    [a[5*i+k] * z[k] / x[i] for i in range(3) for k in range(5)])
        scale = []
        for row,want in zip(observed,expected,strict=True):
            p = next(i for i,v in enumerate(want) if v)
            r = row[p]/want[p]
            if r <= 0 or [r*q for q in want] != row:
                return False
            scale.append(r)
        if prod(scale)!=1:
            return False
    return True

def numeric_units(program):
    # Execute the DAG on every input pair. Does not consult the factor matrices.
    def run(layer,inputs):
        registers = dict(enumerate(inputs,1))
        registers.update({-i:-v for i,v in list(registers.items())})
        for i,(a,b) in enumerate(layer["ops"],1+len(inputs)):
            registers[i] = registers[a]+registers[b]
            registers[-i] = -registers[i]
        return [registers[k] for k in layer["outputs"]]
    left,right,post = program["programs"]
    matches = 0
    for i in range(15):
        for j in range(25):
            u = run(left,[int(s==i) for s in range(15)])
            v = run(right,[int(s==j) for s in range(25)])
            if len(u)!=58 or len(v)!=58:
                return 0
            w = run(post,[a*b for a,b in zip(u,v)])
            target = [0]*15
            if i%5 == j//5:
                target[(i//5)*5+j%5]=1
            if w!=target:
                return 0
            matches += len(w)
    return matches

def stats(t):
    # Clear all denominators globally. Independent of the sparse absolute sum.
    from math import lcm
    D=lcm(*(c.denominator for r in t for v in r for c in v))
    g=[0]*15
    for a,b,w in t:
        s=sum(abs(int(c*D)) for c in a) * sum(abs(int(c*D)) for c in b)
        for i,c in enumerate(w):
            g[i] += s*abs(int(c*D))
    return D,[str(F(v,D**3)) for v in g]
