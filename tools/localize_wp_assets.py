#!/usr/bin/env python3
"""Sjednocení uložení souborů webu do assets/uploads/.

1. Stáhne soubory odkazované z původního WordPressu
   (www.lgrklub.cz/wp-content/uploads/) do assets/uploads/ a přepíše odkazy.
2. Přesune fotky a dokumenty ležící přímo v assets/ (mimo style.css
   a app.js) do assets/uploads/ a přepíše odkazy /assets/<soubor>
   na /assets/uploads/<soubor>.
3. Rozbalí fotky uložené jako SVG obálka (jediný <image> se zakódovanou
   fotkou uvnitř) na skutečné soubory JPG/WebP, přepíše odkazy a do
   _redirects přidá přesměrování ze staré .svg adresy. Skutečná
   vektorová SVG zůstávají nedotčená.
4. Zmenší fotky v assets/uploads/ na webovou velikost (delší strana
   max 1600 px, JPEG/WebP kvalita 82), aby se web načítal rychle.
   Vektorová SVG, PDF, videa a logo s průhledností zůstávají
   nedotčené; už optimalizované fotky se znovu nepřepracovávají
   (manifest tools/optimized-images.json).

Pravidlo: všechny fotky a dokumenty patří do assets/uploads/ — žádná
složka pro jednotlivého psa. Spouští GitHub Actions při každém pushi;
bez změn nic nedělá.
"""
import base64, io, json, os, re, shutil, subprocess, sys
import urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

ROOT = os.getcwd()
PAT = re.compile(r'https?://(?:www\.)?lgrklub\.cz/wp-content/uploads/([^\s"\'<>)]+)')
REL = re.compile(r'(?<![\w/.-])/wp-content/uploads/([^\s"\'<>)]+)')
TEXT_EXT = ('.html', '.css', '.js', '.json', '.xml', '.txt', '.md')
MEDIA_EXT = ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg', '.pdf',
             '.mp4', '.mov', '.doc', '.docx', '.xls', '.xlsx', '.zip')
KEEP_IN_ASSETS = {'style.css', 'app.js'}

def load_pillow():
    try:
        from PIL import Image, ImageOps
        return Image, ImageOps
    except ImportError:
        pass
    try:
        import tempfile
        target = os.path.join(tempfile.gettempdir(), 'lgrklub-pylibs')
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--quiet',
                        '--disable-pip-version-check', '--target', target,
                        'Pillow'], timeout=300, check=True)
        sys.path.insert(0, target)
        from PIL import Image, ImageOps
        return Image, ImageOps
    except Exception as e:
        print(f'Pillow nedostupné ({e}); PNG obálky zůstanou jako PNG '
              'a optimalizace fotek se přeskočí.')
        return None, None

Image, ImageOps = load_pillow()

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

# --- 3. rozbalení SVG obálek s fotkami na skutečné JPG/WebP ---
# Muse umí přes GitHub posílat jen textové soubory, takže nová fotka
# někdy dorazí jako SVG obálka: <svg><image href="data:image/jpeg;
# base64,…"/></svg>. Prohlížeč ji zobrazí, ale soubor je větší a
# optimalizace níže SVG přeskakuje. Obálku proto rozbalíme na skutečný
# soubor, přepíšeme odkazy a starou .svg adresu přesměrujeme.
# Převádí se jen jednoznačná obálka (právě jeden vložený obrázek a
# žádný jiný vykreslovaný obsah); skutečná vektorová SVG se nemění.
DATA_URI = re.compile(
    r'data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/=\s]+)')
SIGNATURES = {
    'jpeg': lambda d: d[:3] == b'\xff\xd8\xff',
    'png': lambda d: d[:8] == b'\x89PNG\r\n\x1a\n',
    'webp': lambda d: d[:4] == b'RIFF' and d[8:12] == b'WEBP',
}

def svg_envelope(path):
    """(formát, data fotky) pro SVG obálku, jinak None."""
    root = ET.parse(path).getroot()
    if root.tag.rsplit('}', 1)[-1] != 'svg':
        return None
    images = []
    for el in root.iter():
        tag = el.tag.rsplit('}', 1)[-1]
        if tag not in ('svg', 'image', 'title', 'desc'):
            return None
        if tag == 'image':
            images.append(el)
        if tag not in ('title', 'desc') and (el.text or '').strip():
            return None
        if (el.tail or '').strip():
            return None
    if len(images) != 1:
        return None
    href = (images[0].get('href')
            or images[0].get('{http://www.w3.org/1999/xlink}href') or '')
    m = DATA_URI.fullmatch(href.strip())
    if not m:
        return None
    fmt = m.group(1)
    data = base64.b64decode(re.sub(r'\s+', '', m.group(2)), validate=True)
    if not data or not SIGNATURES[fmt](data):
        raise ValueError('vložená data neodpovídají deklarovanému formátu')
    return fmt, data

def png_to_webp(data):
    """PNG -> WebP (bezztrátově, pokud vyjde menší, jinak kvalita 92).

    Bez Pillow nebo u animovaného PNG vrátí původní PNG."""
    if Image is None:
        return data, '.png'
    with Image.open(io.BytesIO(data)) as im:
        if getattr(im, 'is_animated', False):
            return data, '.png'
        im.load()
        if im.mode == 'P':
            im = im.convert('RGBA' if 'transparency' in im.info else 'RGB')
        elif im.mode == 'LA':
            im = im.convert('RGBA')
        elif im.mode not in ('RGB', 'RGBA', 'L'):
            im = im.convert('RGBA' if 'A' in im.getbands() else 'RGB')
        buf = io.BytesIO()
        im.save(buf, 'WEBP', lossless=True, method=4)
        lossless = buf.getvalue()
        if len(lossless) < len(data):
            return lossless, '.webp'
        buf = io.BytesIO()
        im.save(buf, 'WEBP', quality=92, method=4)
        return buf.getvalue(), '.webp'

def choose_target(svg_path, ext, data):
    """Cílový soubor vedle obálky; při kolizi s jiným obsahem -2, -3…"""
    stem = os.path.splitext(svg_path)[0]
    n = 1
    while True:
        cand = stem + ('' if n == 1 else f'-{n}') + ext
        if not os.path.exists(cand):
            return cand
        with open(cand, 'rb') as f:
            if f.read() == data:
                return cand
        n += 1

conversions = []
if os.path.isdir(uploads_dir):
    svg_files = []
    for root, dirs, fns in os.walk(uploads_dir):
        dirs.sort()
        for fn in sorted(fns):
            if fn.lower().endswith('.svg'):
                svg_files.append(os.path.join(root, fn))
    for svg_path in svg_files:
        rel = os.path.relpath(svg_path, ROOT).replace(os.sep, '/')
        try:
            env = svg_envelope(svg_path)
            if env is None:
                continue
            fmt, data = env
            if fmt == 'jpeg':
                out, ext = data, '.jpg'
            elif fmt == 'webp':
                out, ext = data, '.webp'
            else:
                out, ext = png_to_webp(data)
            target = choose_target(svg_path, ext, out)
            if not os.path.exists(target):
                tmp = target + '.unwrap-tmp'
                with open(tmp, 'wb') as f:
                    f.write(out)
                os.replace(tmp, target)
            conversions.append({
                'svg_path': svg_path,
                'old_rel': rel,
                'new_rel': os.path.relpath(target, ROOT).replace(os.sep, '/'),
                'before': os.path.getsize(svg_path),
                'after': os.path.getsize(target),
                'ext': ext,
            })
        except Exception as e:
            print(f'Rozbalení SVG obálky přeskočeno u {rel}: {e}')

if conversions:
    links_ok = True
    try:
        # přepsání odkazů na starou .svg cestu (mimo _redirects a .git)
        patterns = [
            (re.compile(r'(?<![\w.-])' + re.escape(c['old_rel'])
                        + r'(?![\w.-])'), c['new_rel'])
            for c in conversions]
        link_count = 0
        for root, dirs, fns in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in ('.git', '.github')]
            for fn in fns:
                if not fn.endswith(TEXT_EXT) or fn == '_redirects':
                    continue
                p = os.path.join(root, fn)
                try:
                    text = open(p, encoding='utf-8').read()
                except (OSError, UnicodeDecodeError):
                    continue
                new = text
                for pat, new_rel in patterns:
                    new, n = pat.subn(new_rel, new)
                    link_count += n
                if new != text:
                    open(p, 'w', encoding='utf-8').write(new)
        # přesměrování starých .svg adres (bez duplicit)
        redir_path = os.path.join(ROOT, '_redirects')
        redir = ''
        if os.path.exists(redir_path):
            redir = open(redir_path, encoding='utf-8').read()
        lines = redir.splitlines()
        sources = {}
        for i, line in enumerate(lines):
            parts = line.split()
            if len(parts) >= 2 and not line.lstrip().startswith('#'):
                sources.setdefault(parts[0], i)
        for c in conversions:
            old_urls = ['/' + c['old_rel']]
            # obálka přidaná přímo do assets/ měla i adresu /assets/<soubor>
            fn = os.path.basename(c['old_rel'])
            if moved.get(fn) == '/' + c['old_rel']:
                old_urls.append('/assets/' + fn)
            for old_url in old_urls:
                line = f"{old_url} /{c['new_rel']} 301"
                if line in lines:
                    continue
                if old_url in sources:
                    lines[sources[old_url]] = line
                else:
                    sources[old_url] = len(lines)
                    lines.append(line)
        new_redir = '\n'.join(lines) + '\n'
        if new_redir != redir:
            open(redir_path, 'w', encoding='utf-8').write(new_redir)
    except Exception as e:
        links_ok = False
        print(f'Přepis odkazů po rozbalení SVG obálek selhal: {e}; '
              'obálky zůstávají a zkusí se to při dalším běhu.')
    if links_ok:
        for c in conversions:
            try:
                os.remove(c['svg_path'])
            except OSError as e:
                print(f"SVG obálku {c['old_rel']} se nepodařilo smazat: {e}")
        by_ext = {}
        for c in conversions:
            by_ext[c['ext']] = by_ext.get(c['ext'], 0) + 1
        before = sum(c['before'] for c in conversions)
        after = sum({c['new_rel']: c['after']
                     for c in conversions}.values())
        print(f"Rozbaleno SVG obálek s fotkami: {len(conversions)} "
              f"({', '.join(f'{n}× {e}' for e, n in sorted(by_ext.items()))}), "
              f'{before/1048576:.1f} MB -> {after/1048576:.1f} MB, '
              f'přepsáno odkazů: {link_count}.')

# --- 4. optimalizace fotek v assets/uploads/ ---
# Fotky z telefonu mají klidně několik MB a web se pak načítá pomalu.
# Každá fotka se proto sama zmenší: delší strana max 1600 px (na karty
# i hero stačí), JPEG/WebP kvalita 82, poměr stran zachován, nikdy se
# nezvětšuje. PNG s průhledností (logo) se jen zmenší, formát se nemění.
# Vektorová SVG, PDF, videa a animované obrázky zůstávají nedotčené.
# Manifest tools/optimized-images.json si pamatuje velikosti už
# zpracovaných fotek, aby se znovu nepřepracovávaly a neztrácela
# se kvalita.
MAX_DIM = 1600
QUALITY = 82
JPEG_MAX_BYTES = 600_000
OPT_EXT = ('.jpg', '.jpeg', '.png', '.webp')
MANIFEST = os.path.join(ROOT, 'tools', 'optimized-images.json')
if Image is not None and os.path.isdir(uploads_dir):
    try:
        manifest = json.load(open(MANIFEST, encoding='utf-8'))
    except Exception:
        manifest = {}
    opt_count, before, after = 0, 0, 0
    for root, dirs, fns in os.walk(uploads_dir):
        for fn in sorted(fns):
            if not fn.lower().endswith(OPT_EXT):
                continue
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
            size = os.path.getsize(p)
            if manifest.get(rel) == size:
                continue
            try:
                with Image.open(p) as im:
                    if getattr(im, 'is_animated', False):
                        manifest[rel] = size
                        continue
                    im = ImageOps.exif_transpose(im)
                    w, h = im.size
                    ext = os.path.splitext(fn)[1].lower()
                    too_big = max(w, h) > MAX_DIM
                    heavy_jpeg = ext in ('.jpg', '.jpeg') and size > JPEG_MAX_BYTES
                    if not too_big and not heavy_jpeg:
                        manifest[rel] = size
                        continue
                    if too_big:
                        scale = MAX_DIM / max(w, h)
                        im = im.resize((max(1, round(w * scale)),
                                        max(1, round(h * scale))),
                                       Image.LANCZOS)
                    tmp = p + '.opt-tmp'
                    if ext in ('.jpg', '.jpeg'):
                        if im.mode not in ('RGB', 'L'):
                            im = im.convert('RGB')
                        im.save(tmp, 'JPEG', quality=QUALITY,
                                optimize=True, progressive=True)
                    elif ext == '.webp':
                        im.save(tmp, 'WEBP', quality=QUALITY, method=4)
                    else:  # PNG: formát ani průhlednost se nemění
                        im.save(tmp, 'PNG', optimize=True)
                new_size = os.path.getsize(tmp)
                if new_size < size:
                    os.replace(tmp, p)
                    opt_count += 1
                    before += size
                    after += new_size
                    manifest[rel] = new_size
                else:
                    os.remove(tmp)
                    manifest[rel] = size
            except Exception as e:
                print(f'Optimalizace přeskočena u {rel}: {e}')
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    new_manifest = json.dumps(manifest, ensure_ascii=False,
                              indent=1, sort_keys=True) + '\n'
    old_manifest = ''
    if os.path.exists(MANIFEST):
        old_manifest = open(MANIFEST, encoding='utf-8').read()
    if new_manifest != old_manifest:
        open(MANIFEST, 'w', encoding='utf-8').write(new_manifest)
    if opt_count:
        print(f'Optimalizováno fotek: {opt_count}, '
              f'{before/1048576:.1f} MB -> {after/1048576:.1f} MB.')
    else:
        print('Optimalizace fotek: žádná fotka zmenšení nepotřebovala.')


# --- Astro větev: po automatice souborů sestavit Astro verzi (Cloudflare build) ---
if os.environ.get('CF_PAGES_BRANCH') == 'astro' and os.path.exists(os.path.join(ROOT, 'package.json')):
    print('Astro build: npm install + npm run build')
    r = subprocess.run(['npm', 'install', '--no-audit', '--no-fund'], cwd=ROOT)
    if r.returncode == 0:
        r = subprocess.run(['npm', 'run', 'build'], cwd=ROOT)
    if r.returncode != 0:
        sys.exit(r.returncode)

sys.exit(1 if failed else 0)
