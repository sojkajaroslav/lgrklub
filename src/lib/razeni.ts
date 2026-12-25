// Ceske razeni jmen: ch po h, diakritika az za zakladnim pismenem,
// mezery a interpunkce se neberou v uvahu (poradi jako na puvodnim webu).
function klic(jmeno: string): [string, number][] {
  const s = jmeno.toLowerCase().replace(/ch/g, 'h\uffff');
  const out: [string, number][] = [];
  for (const znak of s) {
    if (!/[a-z0-9\uffff]/.test(znak) && znak.normalize('NFD').length === 1) continue;
    const rozlozeny = znak.normalize('NFD');
    out.push([rozlozeny[0], rozlozeny.length > 1 ? 1 : 0]);
  }
  return out;
}

export function porovnejCesky(a: string, b: string): number {
  const ka = klic(a);
  const kb = klic(b);
  for (let i = 0; i < Math.min(ka.length, kb.length); i++) {
    if (ka[i][0] !== kb[i][0]) return ka[i][0] < kb[i][0] ? -1 : 1;
    if (ka[i][1] !== kb[i][1]) return ka[i][1] - kb[i][1];
  }
  return ka.length - kb.length;
}
