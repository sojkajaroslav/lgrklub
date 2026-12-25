#!/usr/bin/env python3
"""Automatika souboru webu po prevodu do Astra.

Pravidla (plati pro kazdeho editora, Bob i Kvaka):
- Fotky a dokumenty patri do public/assets/uploads/ do pevnych kategorii:
  fotky/psi, fotky/feny, fotky/stanice, fotky/vrhy, fotky/aktuality,
  fotky/web, protokoly-svodu, dokumenty, videa.
- Soubor, ktery skonci jinde (primo v uploads/, v assets/ nebo odkazovany
  z puvodniho WordPressu), se sam presune do spravne kategorie a odkazy
  se prepisou.
- Fotka ulozena jako SVG obalka (jediny <image> se zakodovanou fotkou)
  se sama prevede na skutecny JPG/WebP, odkazy se prepisou a stara .svg
  adresa se presmeruje. Skutecna vektorova SVG zustavaji nedotcena.
- Fotky se zmensi na nejvys 1200 px na nejdelsi strane (kvalita 82).
  PDF, videa a logo s pruhlednosti se nezmensuji; uz zmensene fotky se
  znovu neprepracovavaji (manifest tools/optimized-images.json).
- Hlaseni o nepouzivanych souborech se pise do tools/nepouzivane-soubory.txt;
  nic se samo nemaze.
- Pri sestaveni na Cloudflare (CF_PAGES) se po automatice spusti Astro build.

Spousti GitHub Actions pri kazdem pushi a Cloudflare jako build command.
"""
import base64, io, json, os, re, shutil, subprocess, sys
import urllib.request, urllib.parse
import xml.etree.ElementTree as ET

ROOT = os.getcwd()
UPLOADS = os.path.join(ROOT, "public", "assets", "uploads")
CATEGORIES = ["fotky/psi", "fotky/feny", "fotky/stanice", "fotky/vrhy",
              "fotky/aktuality", "fotky/web", "protokoly-svodu",
              "dokumenty", "videa"]
MEDIA_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".pdf",
             ".mp4", ".mov", ".doc", ".docx", ".xls", ".xlsx", ".zip", ".pages")
TEXT_EXT = (".html", ".css", ".js", ".json", ".xml", ".txt", ".md", ".astro", ".ts")
MAX_DIM = 1200
QUALITY = 82
MANIFEST = os.path.join(ROOT, "tools", "optimized-images.json")
failed = False


def load_pillow():
    try:
        from PIL import Image, ImageOps
        return Image, ImageOps
    except ImportError:
        pass
    try:
        import tempfile
        target = os.path.join(tempfile.gettempdir(), "lgrklub-pylibs")
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet",
                        "--disable-pip-version-check", "--target", target,
                        "Pillow"], timeout=300, check=True)
        sys.path.insert(0, target)
        from PIL import Image, ImageOps
        return Image, ImageOps
    except Exception as e:
        print(f"Pillow nedostupne ({e}); optimalizace fotek se preskoci.")
        return None, None


Image, ImageOps = load_pillow()


def text_files():
    for base in ("src", "public", "tools"):
        d = os.path.join(ROOT, base)
        if not os.path.isdir(d):
            continue
        for dirpath, dirnames, filenames in os.walk(d):
            dirnames[:] = [x for x in dirnames if x != "node_modules"]
            for fn in filenames:
                if fn.lower().endswith(TEXT_EXT) and fn != "prevod-astro.json":
                    yield os.path.join(dirpath, fn)
    readme = os.path.join(ROOT, "README.md")
    if os.path.exists(readme):
        yield readme


def rewrite_refs(old_url, new_url):
    n = 0
    for p in text_files():
        if p.endswith("_redirects"):
            continue
        try:
            s = open(p, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        if old_url in s:
            open(p, "w", encoding="utf-8").write(s.replace(old_url, new_url))
            n += 1
    return n


def add_redirect(old_url, new_url):
    p = os.path.join(ROOT, "public", "_redirects")
    lines = []
    if os.path.exists(p):
        lines = open(p, encoding="utf-8").read().splitlines()
    rule = f"{old_url} {new_url} 301"
    if rule not in lines:
        lines.append(rule)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def unique_dest(dest):
    if not os.path.exists(dest):
        return dest
    base, ext = os.path.splitext(dest)
    i = 2
    while os.path.exists(f"{base}-{i}{ext}"):
        i += 1
    return f"{base}-{i}{ext}"


def move_file(src, dest_rel):
    """Presune src do public/assets/uploads/<dest_rel>; vrati novou URL."""
    dest = os.path.join(UPLOADS, dest_rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.abspath(src) == os.path.abspath(dest):
        return "/assets/uploads/" + dest_rel.replace(os.sep, "/")
    dest = unique_dest(dest)
    shutil.move(src, dest)
    rel = os.path.relpath(dest, UPLOADS).replace(os.sep, "/")
    return "/assets/uploads/" + rel


# --- 0. jednorazovy prevod ze stareho HTML (manifest tools/prevod-astro.json) ---
prevod_path = os.path.join(ROOT, "tools", "prevod-astro.json")
if os.path.exists(prevod_path):
    prevod = json.load(open(prevod_path, encoding="utf-8"))
    moved = 0
    for old_rel, new_rel in prevod.get("presuny", {}).items():
        src = os.path.join(ROOT, "assets", "uploads", old_rel)
        dest = os.path.join(UPLOADS, new_rel)
        if os.path.exists(src) and not os.path.exists(dest):
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.move(src, dest)
            moved += 1
    for name in ("style.css", "app.js"):
        src = os.path.join(ROOT, "assets", name)
        dest = os.path.join(ROOT, "public", "assets", name)
        if os.path.exists(src) and not os.path.exists(dest):
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.move(src, dest)
    for d in prevod.get("smazat_slozky", []):
        p = os.path.join(ROOT, d)
        if os.path.isdir(p):
            shutil.rmtree(p)
    for f in prevod.get("smazat_soubory", []):
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            os.remove(p)
    assets_dir = os.path.join(ROOT, "assets")
    if os.path.isdir(assets_dir):
        shutil.rmtree(assets_dir, ignore_errors=True)
    os.remove(prevod_path)
    print(f"Prevod do Astra: presunuto souboru {moved}, stare HTML uklizeno.")

os.makedirs(UPLOADS, exist_ok=True)
for cat in CATEGORIES:
    os.makedirs(os.path.join(UPLOADS, cat), exist_ok=True)

# --- 1. soubory odkazovane z puvodniho WordPressu stahnout do kategorii ---
WP_PAT = re.compile(r"https?://(?:www\.)?lgrklub\.cz/wp-content/uploads/([^\s\"'<>)]+)")
for p in list(text_files()):
    if p.endswith("_redirects"):
        continue
    try:
        s = open(p, encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        continue
    for m in set(WP_PAT.findall(s)):
        rel = urllib.parse.unquote(m)
        base = os.path.basename(rel)
        ext = os.path.splitext(base)[1].lower()
        cat = "fotky/web" if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif") else "dokumenty"
        dest = os.path.join(UPLOADS, cat, base)
        if not os.path.exists(dest):
            try:
                url = "https://www.lgrklub.cz/wp-content/uploads/" + m
                data = urllib.request.urlopen(url, timeout=60).read()
                open(dest, "wb").write(data)
                print(f"Stazeno z WordPressu: {base}")
            except Exception as e:
                print(f"Nepodarilo se stahnout {m}: {e}")
                failed = True
                continue
        for scheme in ("https://www.lgrklub.cz", "http://www.lgrklub.cz",
                       "https://lgrklub.cz", "http://lgrklub.cz"):
            rewrite_refs(scheme + "/wp-content/uploads/" + m,
                         f"/assets/uploads/{cat}/{base}")

# --- 2. zatoulane soubory presunout do kategorii ---
# kategorie podle toho, odkud na soubor odkazuje zaznam/stranka
def category_for(base, ext):
    refs = []
    for p in text_files():
        try:
            s = open(p, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        if base in s:
            refs.append(os.path.relpath(p, ROOT).replace(os.sep, "/"))
    for r in refs:
        if r.startswith("src/content/psi/"):
            return "protokoly-svodu" if ext == ".pdf" else "fotky/psi"
        if r.startswith("src/content/feny/"):
            return "protokoly-svodu" if ext == ".pdf" else "fotky/feny"
        if r.startswith("src/content/stanice/"):
            return "fotky/stanice"
        if r.startswith(("src/content/planovane-vrhy/", "src/content/narozene-vrhy/")):
            return "fotky/vrhy"
        if r.startswith("src/content/aktuality/"):
            return "fotky/aktuality" if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif") else "dokumenty"
        if "protokol" in base.lower() or "svod" in base.lower():
            return "protokoly-svodu"
    if ext in (".mp4", ".mov"):
        return "videa"
    if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg"):
        return "fotky/web"
    return "dokumenty"


stray = []
for dirpath, dirnames, filenames in os.walk(UPLOADS):
    rel_dir = os.path.relpath(dirpath, UPLOADS).replace(os.sep, "/")
    if rel_dir in CATEGORIES:
        dirnames[:] = []
        continue
    for fn in filenames:
        if fn.lower().endswith(MEDIA_EXT):
            stray.append(os.path.join(dirpath, fn))
for base_dir in (os.path.join(ROOT, "assets"), os.path.join(ROOT, "public", "assets")):
    if os.path.isdir(base_dir):
        for fn in os.listdir(base_dir):
            p = os.path.join(base_dir, fn)
            if os.path.isfile(p) and fn.lower().endswith(MEDIA_EXT) and fn not in ("style.css", "app.js"):
                stray.append(p)

for src in stray:
    base = os.path.basename(src)
    ext = os.path.splitext(base)[1].lower()
    cat = category_for(base, ext)
    old_rel = None
    if src.startswith(UPLOADS):
        old_rel = os.path.relpath(src, UPLOADS).replace(os.sep, "/")
    new_url = move_file(src, f"{cat}/{base}")
    if old_rel:
        rewrite_refs("/assets/uploads/" + old_rel, new_url)
        if old_rel != new_url.replace("/assets/uploads/", ""):
            add_redirect("/assets/uploads/" + old_rel, new_url)
    print(f"Presunuto do kategorie: {base} -> {new_url}")

# prazdne slozky po presunech uklidit
for dirpath, dirnames, filenames in os.walk(UPLOADS, topdown=False):
    rel_dir = os.path.relpath(dirpath, UPLOADS).replace(os.sep, "/")
    if rel_dir != "." and rel_dir not in CATEGORIES and not os.listdir(dirpath):
        os.rmdir(dirpath)

# --- 3. SVG obalky s fotkami rozbalit na JPG/WebP ---
def unwrap_svg(path):
    try:
        tree = ET.parse(path)
    except ET.ParseError:
        return None
    images = [el for el in tree.getroot().iter()
              if el.tag.rsplit("}", 1)[-1] == "image"]
    if len(images) != 1:
        return None
    href = None
    for k, v in images[0].attrib.items():
        if k.rsplit("}", 1)[-1] == "href":
            href = v
    if not href or not href.startswith("data:image/"):
        return None
    m = re.match(r"data:image/(jpeg|jpg|png|webp);base64,(.*)", href, re.S)
    if not m:
        return None
    data = base64.b64decode(re.sub(r"\s+", "", m.group(2)))
    kind = m.group(1)
    base = os.path.splitext(path)[0]
    if kind in ("jpeg", "jpg"):
        dest, payload = base + ".jpg", data
    elif kind == "webp":
        dest, payload = base + ".webp", data
    else:  # png -> webp, kdyz je mensi, jinak png
        dest, payload = base + ".png", data
        if Image is not None:
            try:
                im = Image.open(io.BytesIO(data))
                buf = io.BytesIO()
                im.save(buf, "WEBP", lossless=True)
                if len(buf.getvalue()) < len(data):
                    dest, payload = base + ".webp", buf.getvalue()
            except Exception:
                pass
    dest = unique_dest(dest) if os.path.exists(dest) else dest
    open(dest, "wb").write(payload)
    os.remove(path)
    return dest


for dirpath, dirnames, filenames in os.walk(UPLOADS):
    for fn in list(filenames):
        if fn.lower().endswith(".svg"):
            p = os.path.join(dirpath, fn)
            dest = unwrap_svg(p)
            if dest:
                old_rel = os.path.relpath(p, UPLOADS).replace(os.sep, "/")
                new_rel = os.path.relpath(dest, UPLOADS).replace(os.sep, "/")
                rewrite_refs("/assets/uploads/" + old_rel, "/assets/uploads/" + new_rel)
                rewrite_refs(fn, os.path.basename(dest))
                add_redirect("/assets/uploads/" + old_rel, "/assets/uploads/" + new_rel)
                print(f"SVG obalka prevedena: {fn} -> {os.path.basename(dest)}")

# --- 4. zmenseni fotek na max 1200 px ---
manifest = {}
if os.path.exists(MANIFEST):
    try:
        manifest = json.load(open(MANIFEST, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        manifest = {}
opt_count = 0
before = after = 0
if Image is not None:
    for dirpath, dirnames, filenames in os.walk(UPLOADS):
        for fn in filenames:
            ext = os.path.splitext(fn)[1].lower()
            if ext not in (".jpg", ".jpeg", ".png", ".webp"):
                continue
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, UPLOADS).replace(os.sep, "/")
            size = os.path.getsize(p)
            if manifest.get(rel) == size:
                continue
            try:
                with Image.open(p) as im:
                    im = ImageOps.exif_transpose(im)
                    w, h = im.size
                    if max(w, h) <= MAX_DIM:
                        manifest[rel] = size
                        continue
                    if ext == ".png" and "logo" in fn.lower() and im.mode in ("RGBA", "LA", "P"):
                        manifest[rel] = size  # logo s pruhlednosti nechat
                        continue
                    scale = MAX_DIM / max(w, h)
                    im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))),
                                   Image.LANCZOS)
                    tmp = p + ".opt-tmp"
                    if ext in (".jpg", ".jpeg"):
                        if im.mode not in ("RGB", "L"):
                            im = im.convert("RGB")
                        im.save(tmp, "JPEG", quality=QUALITY, optimize=True, progressive=True)
                    elif ext == ".webp":
                        im.save(tmp, "WEBP", quality=QUALITY, method=4)
                    else:
                        im.save(tmp, "PNG", optimize=True)
                new_size = os.path.getsize(tmp)
                if True:  # rozhoduje rozmer max 1200 px, ne pocet bajtu
                    os.replace(tmp, p)
                    opt_count += 1
                    before += size
                    after += new_size
                    manifest[rel] = new_size
                else:
                    os.remove(tmp)
                    manifest[rel] = size
            except Exception as e:
                print(f"Optimalizace preskocena u {rel}: {e}")
    new_manifest = json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    old_manifest = open(MANIFEST, encoding="utf-8").read() if os.path.exists(MANIFEST) else ""
    if new_manifest != old_manifest:
        os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
        open(MANIFEST, "w", encoding="utf-8").write(new_manifest)
    if opt_count:
        print(f"Zmenseno fotek: {opt_count}, {before/1048576:.1f} MB -> {after/1048576:.1f} MB.")

# --- 5. kontrola odkazu ze zaznamu + hlaseni o nepouzivanych souborech ---
all_text = ""
for p in text_files():
    if p.endswith(("_redirects", "nepouzivane-soubory.txt", "optimized-images.json")):
        continue
    try:
        all_text += open(p, encoding="utf-8").read() + "\n"
    except (OSError, UnicodeDecodeError):
        pass
unused = []
for dirpath, dirnames, filenames in os.walk(UPLOADS):
    for fn in filenames:
        rel = os.path.relpath(os.path.join(dirpath, fn), UPLOADS).replace(os.sep, "/")
        if fn not in all_text and rel not in all_text:
            unused.append(rel)
report = ("Soubory v public/assets/uploads/, na ktere nic neodkazuje.\n"
          "Nic se samo nemaze; smazani az po potvrzeni Jardy.\n\n"
          + ("\n".join(sorted(unused)) if unused else "(zadne)") + "\n")
report_path = os.path.join(ROOT, "tools", "nepouzivane-soubory.txt")
old_report = open(report_path, encoding="utf-8").read() if os.path.exists(report_path) else ""
if report != old_report:
    open(report_path, "w", encoding="utf-8").write(report)
print(f"Nepouzivanych souboru: {len(unused)} (tools/nepouzivane-soubory.txt)")

# --- 6. Cloudflare build: sestavit Astro verzi ---
if os.environ.get("CF_PAGES") and os.path.exists(os.path.join(ROOT, "package.json")):
    print("Astro build: npm install + npm run build")
    cmd = ["npm", "ci", "--no-audit", "--no-fund"] if os.path.exists(
        os.path.join(ROOT, "package-lock.json")) else ["npm", "install", "--no-audit", "--no-fund"]
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode == 0:
        r = subprocess.run(["npm", "run", "build"], cwd=ROOT)
    if r.returncode != 0:
        sys.exit(r.returncode)

sys.exit(1 if failed else 0)
