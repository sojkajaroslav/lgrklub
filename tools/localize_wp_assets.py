#!/usr/bin/env python3
"""Sjednocení uložení souborů webu do assets/uploads/.

1. Stáhne soubory odkazované z původního WordPressu
   (www.lgrklub.cz/wp-content/uploads/) do assets/uploads/ a přepíše odkazy.
2. Přesune fotky a dokumenty ležící přímo v assets/ (mimo style.css
   a app.js) do assets/uploads/ a přepíše odkazy /assets/<soubor>
   na /assets/uploads/<soubor>.

Pravidlo: všechny fotky a dokumenty patří do assets/uploads/ — žádná
složka pro jednotlivého psa. Spouští GitHub Actions při každém pushi;
bez změn nic nedělá.
"""
import os, re, shutil, sys, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

ROOT = os.getcwd()
PAT = re.compile(r'https?://(?:www\.)?lgrklub\.cz/wp-content/uploads/([^\s"\'<>)]+)')
REL = re.compile(r'(?<![\w/.-])/wp-content/uploads/([^\s"\'<>)]+)')
TEXT_EXT = ('.html', '.css', '.js', '.json', '.xml', '.txt', '.md')
MEDIA_EXT = ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.pdf',
             '.mp4', '.mov', '.doc', '.docx', '.xls', '.xlsx', '.zip')
KEEP_IN_ASSETS = {'style.css', 'app.js'}

# --- 2. přesun médií z assets/ do assets/uploads/ ---
assets_dir = os.path.join(ROOT, 'assets')
uploads_dir = os.path.join(assets_dir, 'uploads')
moved = {}
if os.path.isdir(assets_dir):
    for fn in sorted(os.listdir(assets_dir)):
        src = os.path.join(assets_dir, fn)
        if (os.path.isfile(src) and fn not in KEEP_IN_ASSETS
                and fn.lower().endswith(MEDIA_EXT)):
            os.makedirs(uploads_dir, exist_ok=True)
            dest = os.path.join(uploads_dir, fn)
            if os.path.exists(dest):
                os.remove(src)
            else:
                shutil.move(src, dest)
            moved[fn] = '/assets/uploads/' + fn
if moved:
    print(f'Přesunuto do assets/uploads/: {len(moved)} souborů: '
          + ', '.join(sorted(moved)))

# --- 1. stažení souborů z WordPressu ---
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

ok, failed, total = {}, [], 0
if urls:
    print(f'Nalezeno {len(urls)} souborů z WordPressu v {len(files)} textových souborech.')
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
    print(f'Staženo/ověřeno: {len(ok)} souborů, {total/1048576:.1f} MB.')

# --- přepsání odkazů ---
def sub_wp(m):
    rel = m.group(1)
    return '/assets/uploads/' + rel if rel in ok else m.group(0)

rewritten = 0
for root, dirs, fns in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in ('.git', '.github')]
    for fn in fns:
        if not fn.endswith(TEXT_EXT):
            continue
        p = os.path.join(root, fn)
        text = open(p, encoding='utf-8', errors='ignore').read()
        new = text
        if ok:
            new, n = PAT.subn(sub_wp, new)
            new, n2 = REL.subn(sub_wp, new)
            rewritten += n + n2
        for fn_moved, new_path in moved.items():
            for old in ('/assets/' + fn_moved, 'assets/' + fn_moved):
                if old in new and '/assets/uploads/' + fn_moved not in old:
                    cnt = new.count(old)
                    # nepřepisovat už správné /assets/uploads/… odkazy
                    new = new.replace('/assets/uploads/' + fn_moved, '\0')
                    new = new.replace(old, new_path if old.startswith('/') else 'assets/uploads/' + fn_moved)
                    new = new.replace('\0', '/assets/uploads/' + fn_moved)
                    rewritten += cnt
        if new != text:
            open(p, 'w', encoding='utf-8').write(new)

print(f'Přepsáno odkazů: {rewritten}.')
for url, err in failed:
    print('CHYBA:', url, err)
sys.exit(1 if failed else 0)
