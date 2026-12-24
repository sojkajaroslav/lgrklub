# Web Lagotto Romagnolo klubu — nový web (migrace z WordPressu)

Statický web klubu, postavený 22. 12. 2026 z obsahu původního
WordPress webu na lgrklub.cz. Zatím běží jako náhled na
https://lgrklub.pages.dev/ — živá doména se přepne až po schválení.
Adresy stránek jsou zachované stejné jako na původním webu
(`/chovni-psi/`, `/aktuality/…`, …).

## Pravidlo uložení souborů

**Všechny fotky a dokumenty** (psi, feny, chovatelské stanice,
protokoly ze svodů, PDF ke stažení) patří do složky
**`assets/uploads/`** — žádná složka pro jednotlivého psa ani
jiné rozházené umístění. V `assets/` samotné leží jen
`style.css` a `app.js`. Složky v kořenu repozitáře jsou jen
stránky webu.

Kdyby se fotka nebo dokument přesto ocitly jinde (přímo
v `assets/` nebo odkazované z původního WordPressu), automatika
(`tools/localize_wp_assets.py`, spouští GitHub Actions při každém
pushi) je sama přesune do `assets/uploads/` a přepíše odkazy.

Když Muse přidá fotku jako SVG obálku (textový soubor `.svg`
s vloženou zakódovanou fotkou, protože přes GitHub umí posílat jen
text), stejná automatika ji sama převede na skutečný soubor
JPG/WebP v `assets/uploads/`, přepíše odkazy a starou `.svg`
adresu přesměruje. Způsob práce se kvůli tomu měnit nemusí.

## Automatické zmenšování fotek

Fotky se nemusí před nahráním nijak upravovat. Stejná automatika
každou fotku v `assets/uploads/` sama zmenší na webovou velikost —
delší strana max 1600 px, kvalita 82 — aby se web načítal rychle.
Logo s průhledností, skutečná vektorová SVG, PDF a videa
zůstávají nedotčené a už zmenšené fotky se znovu
nepřepracovávají.

## Struktura

- `index.html` a podsložky — stránky webu (HTML)
- `assets/style.css`, `assets/app.js` — vzhled a chování webu
- `assets/uploads/` — všechny fotky a dokumenty
- `tools/localize_wp_assets.py` — automatické sjednocení uložení

## Poznámky

- Vzhled: světlejší hnědo-oranžová, písma Marcellus + Nunito Sans
  Light, responzivní, mobilní menu.
- Seznamy (psi, feny, stanice, vrhy) mají vyhledávání bez
  diakritiky a počty se přepočítávají automaticky podle karet.
- Fotky na kartách se zobrazují celé bez ořezu, s rozmazaným
  pozadím z téže fotky.
- `/kontakty/` přesměruje na zachovanou adresu `/kontakty-2/`.
