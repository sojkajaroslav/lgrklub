# Web Lagotto Romagnolo klubu (Astro)

Statický web klubu postavený v Astru. Adresy stránek jsou stejné jako na
původním WordPress webu (`/chovni-psi/`, `/aktuality/…`, …).
Hlavní větev vydává náhled https://lgrklub.pages.dev/ přes Cloudflare Pages;
živá doména lgrklub.cz se přepne až po schválení.

## Kde co je

- `src/pages/` — stránky webu, název souboru = adresa stránky
  (`src/pages/chovni-psi.astro` → `/chovni-psi/`).
- `src/content/psi/`, `feny/`, `stanice/`, `planovane-vrhy/`,
  `narozene-vrhy/` — každý pes/fena/stanice/vrh jeden soubor záznamu.
  Záznamy na sebe neodkazují; jména rodičů a názvy stanic se píšou
  jako obyčejný text.
- `src/content/aktuality/` — každá aktualita jeden soubor.
- `src/components/` — hlavička, patička a karty (každá jen jednou).
- `public/assets/uploads/` — fotky a dokumenty v kategoriích (níže).
- `public/_redirects` — přesměrování starých adres.
- `tools/localize_wp_assets.py` — automatika souborů (viz níže).

## Jak přidat záznam

Nový pes/fena/stanice/vrh = jeden nový soubor podle vzoru ve složce
`src/content/vzory/` (vzory se na web nevydávají) + fotka do příslušné
kategorie. Seznam se sám seřadí a počty se přepočítají:

- psi, feny, stanice podle české abecedy (včetně „ch“ po „h“),
- plánované vrhy podle `datum_pridani`, nejnovější nahoře,
- narozené vrhy podle `datum_narozeni`, nejnovější nahoře.

Protokol z popisného svodu: soubor PDF do
`public/assets/uploads/protokoly-svodu/` a jeho název do pole
`protokol_svodu` v záznamu; na kartě se u hesla „Popisný svod“ zobrazí
„ANO (ke stažení ZDE)“. Vyřazený z chovu: `aktivni: false` — záznam
ze seznamu zmizí, údaje zůstanou.

Nová aktualita = jeden soubor v `src/content/aktuality/` podle vzoru.
Nová stránka = jeden soubor v `src/pages/` + položka v menu
v `src/components/Header.astro`.

## Pravidlo uložení souborů

Všechny fotky a dokumenty patří do `public/assets/uploads/` do pevných
kategorií — žádná složka pro jednotlivého psa, nové kategorie bez domluvy:

- `fotky/psi/`, `fotky/feny/`, `fotky/stanice/`, `fotky/vrhy/`,
  `fotky/aktuality/`, `fotky/web/` (logo, slideshow, bannery, fotky stránek),
- `protokoly-svodu/` — protokoly z popisných svodů,
- `dokumenty/` — ostatní PDF a dokumenty (formuláře, zápisy, výsledky),
- `videa/`.

Název souboru výstižný, bez háčků a mezer. Záznam odkazuje jen názvem
souboru, kategorii určí šablona podle druhu záznamu.

Automatika (`tools/localize_wp_assets.py`, GitHub Actions při každém
pushi i Cloudflare build) sama:

- přesune zatoulaný soubor do správné kategorie a přepíše odkazy,
- převede fotku uloženou jako SVG obálku na skutečný JPG/WebP
  (Muse přes GitHub posílá jen text, způsob práce se měnit nemusí),
- zmenší fotky na nejvýš 1200 px na nejdelší straně (PDF a videa ne),
- zapíše nepoužívané soubory do `tools/nepouzivane-soubory.txt`
  (nic se samo nemaže; mazání až po potvrzení).

## Sestavení

`npm install` a `npm run build` → hotový web v `dist/`.
Na Cloudflare je build command `python3 tools/localize_wp_assets.py`,
který po automatice souborů Astro sám sestaví.
