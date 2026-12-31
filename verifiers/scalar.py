"""Executable semantics of a signed program. No coefficient file is read."""
import json
from pathlib import Path
import sys

def execute(p,inputs):
    if p['n']!=len(inputs):
        raise ArithmeticError('input count')
    mem=[0,*inputs]
    def at(k):
        if type(k)!=int or k==0 or abs(k)>=len(mem):
            raise ArithmeticError('register')
        return -mem[-k] if k<0 else mem[k]
    for left,right in p['ops']:
        mem.append(at(left)+at(right))
    return [at(x) for x in p['outputs']]

def test(doc):
    a,b,w=doc['programs']
    count=0
    for row in range(3):
        for k in range(5):
            A=[0]*15
            A[5*row+k]=1
            left=execute(a,A)
            for h in range(5):
                for col in range(5):
                    B=[0]*25
                    B[5*h+col]=1
                    right=execute(b,B)
                    products=[x*y for x,y in zip(left,right,strict=True)]
                    if len(products)!=58:
                        raise ArithmeticError('products')
                    expected=[0]*15
                    if k==h:
                        expected[5*row+col]=1
                    if execute(w,products)!=expected:
                        raise ArithmeticError('unit product')
                    count+=1
    return count

if __name__=='__main__':
    for path in sys.argv[1:]:
        print('OK',test(json.loads(Path(path).read_text())))
