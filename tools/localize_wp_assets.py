#!/usr/bin/env python3
"""Stáhne soubory odkazované z původního WordPressu (www.lgrklub.cz/wp-content/uploads/)
do assets/uploads/ a přepíše odkazy na lokální cesty. Spouští GitHub Actions,
aby web byl samostatný i po vypnutí WordPressu. Bez výskytu odkazů nic nedělá."""
import os, re, sys, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

ROOT = os.getcwd()
PAT = re.compile(r'https?://(?:www\.)?lgrklub\.cz/wp-content/uploads/([^\s"\'<>)]+)')
REL = re.compile(r'(?<![\w/.-])/wp-content/uploads/([^\s"\'<>)]+)')
TEXT_EXT = ('.html', '.css', '.js', '.json', '.xml', '.txt', '.md')

urls = {}
files = []
for root, dirs, fns in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in ('.git', '.github')]
    for fn in fns:
        if fn.endswith(TEXT_EXT):
            p = os.path.join(root, fn)
            text = open(p, encoding='utf-8', errors='ignore').read()
            found = PAT.findall(text) + REL.findall(text)
            if found:
                files.append(p)
                for rel in found:
                    urls[rel] = 'https://www.lgrklub.cz/wp-content/uploads/' + rel

if not urls:
    print('Žádné odkazy na wp-content, nic se nedělá.')
    sys.exit(0)

print(f'Nalezeno {len(urls)} souborů v {len(files)} textových souborech.')
ok, failed, total = {}, [], 0
def fetch(item):
    rel, url = item
    dest = os.path.join(ROOT, 'assets', 'uploads', urllib.parse.unquote(rel))
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return rel, os.path.getsize(dest), None
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    err = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            data = urllib.request.urlopen(req, timeout=60).read()
            if not data:
                raise ValueError('prázdný soubor')
            open(dest, 'wb').write(data)
            return rel, len(data), None
        except Exception as e:
            err = str(e)
    return rel, 0, (url, err)

with ThreadPoolExecutor(max_workers=16) as ex:
    for rel, size, err in ex.map(fetch, sorted(urls.items())):
        if err:
            failed.append(err)
        else:
            ok[rel] = size; total += size

def sub(m):
    rel = m.group(1)
    return '/assets/uploads/' + rel if rel in ok else m.group(0)

rewritten = 0
for p in files:
    text = open(p, encoding='utf-8').read()
    new, n = PAT.subn(sub, text)
    new, n2 = REL.subn(sub, new)
    if new != text:
        open(p, 'w', encoding='utf-8').write(new)
        rewritten += n + n2

print(f'Staženo/ověřeno: {len(ok)} souborů, {total/1048576:.1f} MB. Přepsáno odkazů: {rewritten}.')
for url, err in failed:
    print('CHYBA:', url, err)
sys.exit(1 if failed else 0)
