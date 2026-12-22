# Web Lagotto Romagnolo klubu — prototyp migrace z WordPressu

Statický prototyp nového webu klubu, postavený 22. 12. 2026 z obsahu
současného WordPress webu na lgrklub.cz. Živý web se nijak nemění —
tenhle repozitář slouží zatím jen jako náhled k prohlédnutí a schválení
vzhledu. Adresy stránek jsou zachované stejné jako na současném webu
(`/chovni-psi/`, `/aktuality/…`, …).

Fotky a soubory se v náhledu načítají ze současného webu
(`www.lgrklub.cz/wp-content/uploads/…`); do repozitáře se přesunou
až při plné migraci.

## Struktura

- `index.html` a podsložky — hotové stránky prototypu (HTML)
- `assets/style.css`, `assets/app.js` — vzhled a chování webu
- `assets/img/`, `assets/files/` — v náhledu prázdné (viz `.gitignore`),
  fotky a dokumenty se načítají z původního webu

## Jak přidat aktualitu

Aktuality se spravují jako datové soubory: jedna novinka = jeden JSON
soubor (`RRRR-MM-DD-slug.json` s poli `titulek`, `datum`, `slug`,
`kategorie`, `stitky`, `perex`, `nahledova_fotka`, `obsah_html`).
Po přidání souboru se web znovu sestaví build skriptem (Python 3 +
Pillow) a novinka se sama objeví v seznamu aktualit i mezi
nejnovějšími na úvodní stránce. Stejně se upravují i seznamy chovných
psů a fen, stanic a vrhů — editací příslušného datového souboru
a spuštěním buildu.

V praxi stačí říct Muse „přidej aktualitu …“ a o zbytek se postará.

## Poznámky

- Vzhled: zemité tóny plemene (krémová, písková, lagotto hnědá,
  terakota), písma Fraunces + Source Sans 3, responzivní, mobilní menu.
- Seznamy (psi, feny, stanice, vrhy) mají vyhledávání bez diakritiky.
- `/kontakty/` přesměruje na zachovanou adresu `/kontakty-2/`.
