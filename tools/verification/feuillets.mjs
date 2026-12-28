/** Contrôle la cinématique du livre sans navigateur : aucune feuille en vol ne doit traverser une page posée ni sa voisine. Usage : npm run feuillets */
import { Feuille, NS, NZ } from '../../src/scripts/scene/feuillets.ts';

const coupe = (f, j) => Array.from({ length: NS + 1 }, (_, i) => { const p = f.recto.getAttribute('position'), k = j * (NS + 1) + i; return [p.getX(k), p.getY(k)]; });
/** Croisement franc de deux segments ; rend la profondeur du plus petit dépassement. */
const croise = (a, b, c, d) => {
  const o = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]), n = (p, q) => Math.hypot(q[0] - p[0], q[1] - p[1]);
  const x1 = o(a, b, c) / n(a, b), x2 = o(a, b, d) / n(a, b), x3 = o(c, d, a) / n(c, d), x4 = o(c, d, b) / n(c, d);
  return x1 * x2 < 0 && x3 * x4 < 0 ? Math.min(Math.abs(x1), Math.abs(x2), Math.abs(x3), Math.abs(x4)) : 0;
};
const pire = { d: 0 };
const comparer = (f, g, quoi) => {
  for (const j of [0, 2, 4, 5, 7, NZ]) {
    const a = coupe(f, j), b = coupe(g, j);
    // Les quatre premiers points sont dans la couture, cachés par le pli.
    for (let i = 4; i < NS; i++) for (let k = Math.max(4, i - 6); k < Math.min(NS, i + 6); k++) { const d = croise(a[i], a[i + 1], b[k], b[k + 1]); if (d > pire.d) Object.assign(pire, { d, quoi, i, j }); }
  }
};
const sine = (t) => 0.5 - Math.cos(Math.PI * Math.min(1, Math.max(0, t))) / 2, p2 = (t) => { t = Math.min(1, Math.max(0, t)); return t < 0.5 ? 4 * t ** 3 : 1 - 4 * (1 - t) ** 3; };
const droite = new Feuille(), gauche = new Feuille(), vol = new Feuille();
droite.poser(0, Math.PI); gauche.poser(1, Math.PI);
for (let n = 1; n < 160; n++) { const t = n / 160; vol.poser(t, Math.PI, 0.0018, 0.0018, 2.4); comparer(vol, droite, `tour ${t} contre droite`); comparer(vol, gauche, `tour ${t} contre gauche`); }
const libres = Array.from({ length: 5 }, () => new Feuille());
for (let s = 1.75; s < 4; s += 1 / 60) {
  const bloc = Math.PI * p2((s - 0.68) / 2.6), t = libres.map((_, i) => sine((s - 1.75 - i * 0.26) / 1.15));
  droite.poser(0, bloc); gauche.poser(1, bloc);
  libres.forEach((f, i) => f.poser(t[i], bloc, 0.0018 + (4 - i) * 0.0006, 0.0018 + i * 0.0006, i * 1.9));
  t.forEach((x, i) => { if (!(x > 0 && x < 1)) return; comparer(libres[i], droite, `ouverture ${s.toFixed(2)} feuillet ${i} contre droite`); comparer(libres[i], gauche, `ouverture ${s.toFixed(2)} feuillet ${i} contre gauche`); if (t[i + 1] > 0 && t[i + 1] < 1) comparer(libres[i], libres[i + 1], `ouverture ${s.toFixed(2)} feuillets ${i} et ${i + 1}`); });
}
console.log(pire.d ? `Dépassement maximal : ${pire.d.toFixed(5)} (${pire.quoi}, point ${pire.i}, rangée ${pire.j})` : 'Aucun croisement.');
process.exit(pire.d > 0.0001 ? 1 : 0);
