"""Project inventory. Only the current sprint is writable."""
import hashlib
import json
from pathlib import Path
BASE = Path(__file__).resolve().parent
LOCK = BASE/'lead_audit/protected.json'

def scan():
    index = {}
    for node in sorted(BASE.parent.iterdir()):
        if node == BASE:
            continue
        if node.is_symlink():
            raise ValueError('unexpected link')
        items = sorted(node.rglob('*')) if node.is_dir() else (node,)
        for p in items:
            if p.is_symlink() or p.name.startswith('.env'):
                raise ValueError('unexpected protected file')
            if p.is_file():
                with p.open('rb') as f:
                    index[p.relative_to(BASE.parent).as_posix()] = hashlib.file_digest(f, 'blake2s').hexdigest()
    return index

def check():
    entries = json.loads(LOCK.read_text())
    if scan() != entries:
        raise ValueError('protected inventory differs')
    return len(entries)

if __name__=='__main__':
    entries = scan()
    with LOCK.open('x') as stream:
        json.dump(entries, stream, indent=1)
    print('protected',check())
