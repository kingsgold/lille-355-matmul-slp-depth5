"""Exact sparse Brent contraction. CLI: verify_brent.py FILE m n p r Z|Q|Fprime."""
from fractions import Fraction
from itertools import product
from math import isqrt
from pathlib import Path
import re
import sys


class Mismatch(Exception):
    pass


def modulus(ring):
    if ring in ('Z', 'Q'):
        return None
    if not re.fullmatch(r'F[1-9][0-9]{0,9}', ring):
        raise ValueError('domain')
    q = int(ring[1:])
    if not 2 <= q <= 2147483647 or any(q % i == 0 for i in range(2, isqrt(q) + 1)):
        raise ValueError('not a supported prime')
    return q


def coefficient(token, ring, q, denominators):
    if not re.fullmatch(r'-?(?:0|[1-9][0-9]{0,127})(?:/[1-9][0-9]{0,127})?', token):
        raise ValueError('not an exact coefficient')
    a, sep, b = token.partition('/')
    if ring == 'Z':
        if sep:
            raise ValueError('fraction in Z')
        return int(a)
    d = int(b or '1')
    if q is not None:
        # Check the written denominator before any cancellation.
        return (int(a) * pow(d, -1, q)) % q
    if d != 1:
        denominators.add(b)
    return Fraction(int(a), d)


def read_scheme(path, expected):
    with Path(path).open('rb') as fh:
        raw = fh.read(4194305)
    if len(raw) > 4194304 or re.search(rb'[^\t\r\n -~]', raw):
        raise ValueError('size or encoding')
    header, *rows = raw.decode('ascii').removesuffix('\n').split('\n')
    if len(expected) != 5 or header.split() != ['brent-v1', *expected]:
        raise ValueError('expected m n p r domain must match header')
    if not all(re.fullmatch('[1-9][0-9]{0,2}', s) for s in expected[:4]):
        raise ValueError('dimensions')
    m, n, p, r = map(int, expected[:4])
    if max(m, n, p) > 16 or m*n*p > 512 or r > 512 or len(rows) != r:
        raise ValueError('size or term count')
    ring = expected[4]
    q = modulus(ring)
    terms, denominators = [], set()
    for line in rows:
        triple = []
        for data, size in zip(line.split('|'), (m*n, n*p, m*p), strict=True):
            tokens = data.split()
            if len(tokens) != size:
                raise ValueError('factor size')
            vector = [coefficient(s, ring, q, denominators) for s in tokens]
            if not any(vector):
                raise ValueError('zero factor')
            triple.append(vector)
        terms.append(triple)
    if sum(map(len, denominators)) > 1024:
        raise ValueError('denominator budget')
    return (m, n, p), q, terms


def verify(shape, q, terms):
    m, n, p = shape
    sums = {}
    for triple in terms:
        factors = [[(i, x) for i, x in enumerate(vec) if x] for vec in triple]
        for (a, u), (b, v), (c, w) in product(*factors):
            key = a, b, c
            sums[key] = sums.get(key, 0) + u*v*w
    # Check the full tensor, including all coordinates absent from the sparse sum.
    for a, b, c in product(range(m*n), range(n*p), range(m*p)):
        i, j = divmod(a, n)
        h, k = divmod(b, p)
        want = int(j == h and c == i*p+k)
        got = sums.get((a, b, c), 0)
        if q is not None:
            got %= q
        if got != want:
            raise Mismatch(f'A[{a}] B[{b}] C[{c}] expected {want}')
    return (m*n*p)**2


def main(args):
    if len(args) != 6:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        print('OK', verify(*read_scheme(args[0], args[1:])))
    except Mismatch as exc:
        print('MISMATCH', exc, file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print('INVALID', exc, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
