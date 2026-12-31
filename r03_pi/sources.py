"""Public HTTPS GET only. Keep extracted rows, not remote scripts or large HTML dumps."""
import datetime as dt
import html
import json
from pathlib import Path
import re
import subprocess
import sys

cells = ['345', '355', '445', '455']
base = 'https://fmm.univ-lille.fr/'
urls = dict(index=base, **{c: base+'x'.join(c)+'.html' for c in cells},
            alpha='https://arxiv.org/html/2506.13131',
            arai='https://arxiv.org/html/2312.16960',
            rings='https://raw.githubusercontent.com/dronperminov/FastMatrixMultiplication/HEAD/docs/ranks.md',
            recent='https://arxiv.org/list/cs.SC/recent',
            related='https://arxiv.org/html/2606.02480')

def clean(x):
    return ' '.join(html.unescape(re.sub('<[^>]*>', ' ', x)).split())

def rows(doc):
    return re.findall(r'<tr\b[^>]*>.*?</tr>', doc, re.S|re.I)

def extract(k, doc):
    if k == 'index':
        return {c: [clean(r) for r in rows(doc) if 'href="'+'x'.join(c)+'.html"' in r] for c in cells}
    if k in cells:
        return [clean(r) for r in re.findall(r'<h1>(.*?)</h1>', doc, re.S)[:1]] + [clean(doc.split('Algorithm definition</h1>')[-1].split('</section>')[0])[:650]]
    if k == 'rings':
        return [l[:420] for l in doc.splitlines() if re.match(r'^#|^\|.*?(?:3\D{1,6}[45]\D{1,6}5|4\D{1,6}[45]\D{1,6}5|[Rr]ank)', l)][:45]
    if k == 'recent':
        return [clean(r)[:220] for r in re.findall(r'<div class="list-title.*?</div>', doc,re.S) if 'multiplicat' in r.lower() or 'tensor' in r.lower()]
    info = {'title':clean(doc.partition('</title>')[0].split('<title>')[-1])[:160]}
    info['tables'] = [[clean(r)[:420] for i,r in enumerate(rows(t)) if i < 2 or any(re.search(r'(?<!\d)' + r'\D{1,8}'.join(c)+r'(?!\d)', clean(r)) for c in cells)] for t in re.findall(r'<table\b[^>]*>.*?</table>',doc,re.S|re.I) if rows(t)]
    info['mentions'] = [clean(t)[:580] for t in re.findall(r'<p\b[^>]*>.*?</p>',doc,re.S) if re.search(r'(?:rank.?60|non.lift|4\D{1,5}4\D{1,5}5|rectangular matr)',clean(t),re.I)][:5]
    return info

if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(exist_ok=False)
    for k in sys.argv[2:] or urls:
        url = urls[k]
        entry = dict(url=url, utc=dt.datetime.now(dt.UTC).isoformat())
        p = subprocess.run(['curl','-qfsSL','--proto','=https','--max-time','15','--max-filesize','12000000',url],stdout=subprocess.PIPE)
        if p.returncode:
            entry['curl_error'] = p.returncode
        else:
            entry['extract'] = extract(k,p.stdout.decode('utf-8','replace'))
        (out/(k+'.json')).write_text(json.dumps(entry,ensure_ascii=False,indent=2)+'\n')
        print(k, str(entry.get('extract','failed'))[:140],flush=True)
