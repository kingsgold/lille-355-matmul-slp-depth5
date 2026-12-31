"""Recreate the two exact integer flips directly from the r04 witness, without search."""
from pathlib import Path

def integer_rows(path):
    first,*lines = path.read_text().splitlines()
    if first!='brent-v1 3 5 5 58 Z' or len(lines)!=58:
        raise ValueError('integer schema')
    return [[tuple(map(int,f.split())) for f in row.split('|')] for row in lines]

def recover(source):
    rows = integer_rows(source)
    def add(a,b):
        return tuple(x+y for x,y in zip(a,b,strict=True))
    def sub(a,b):
        return tuple(x-y for x,y in zip(a,b,strict=True))
    if rows[34][0]!=rows[54][0] or rows[47][2]!=rows[48][2]:
        raise ValueError('shared factors')
    rows[34][1]=sub(rows[34][1],rows[54][1])
    rows[54][2]=add(rows[54][2],rows[34][2])
    rows[48][0]=add(rows[48][0],rows[47][0])
    rows[47][1]=sub(rows[47][1],rows[48][1])
    return rows
