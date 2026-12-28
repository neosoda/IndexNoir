/** Composition des pages du grimoire : papier, caractères et fac-similés dessinés dans un canevas. */
import * as THREE from 'three';
import manicule from '@/data/manicule.json';

export interface Entree { t: string; d: string; href: string }
export interface Salle { nom: string; href: string; intro: string; image: { src: string; l: number; h: number; href: string }; legende: string; entrees: Entree[]; total: string }
export interface Zone { x: number; y: number; w: number; h: number; texte: string; href?: string; aller?: number }
export interface Page { texture: THREE.CanvasTexture; zones: Zone[]; designer(z: number): void; /** Résolue quand le papier et la gravure sont peints. */ prete: Promise<unknown> }

const L = 1024, HT = 1566, ENCRE = '#241810', ROUGE = '#6a1f28', BRUN = '#5b4633';
const TITRE = '"IM Fell Double Pica"', TEXTE = '"EB Garamond Variable"';
const main = new Path2D(manicule.d);

// Décodées hors du fil principal : dessiner une gravure ne doit pas retenir une image de l'animation.
const images = new Map<string, Promise<ImageBitmap>>();
const charger = (src: string) => {
  if (!images.has(src)) images.set(src, fetch(src).then((r) => { if (!r.ok) throw new Error(src); return r.blob(); }).then((b) => createImageBitmap(b)));
  return images.get(src)!;
};
export const preparer = () => Promise.all([charger('/scene/papier.webp'), document.fonts.load(`60px ${TITRE}`), document.fonts.load(`italic 60px ${TITRE}`), document.fonts.load(`36px ${TEXTE}`)]);

function lignes(c: CanvasRenderingContext2D, t: string, l: number, premieres = 0, retrait = 0) {
  const out: string[] = [];
  let cur = '';
  for (const m of t.split(' ')) { const e = cur ? `${cur} ${m}` : m; if (c.measureText(e).width > l - (out.length < premieres ? retrait : 0) && cur) { out.push(cur); cur = m; } else cur = e; }
  return [...out, cur];
}
/** Réduit le corps jusqu'à ce que le texte tienne : un titre n'est jamais coupé. */
const ajuster = (c: CanvasRenderingContext2D, t: string, l: number, corps: number, style = '') => { do { c.font = `${style}${corps}px ${TITRE}`; } while (c.measureText(t).width > l && --corps > 22); };
const rogner = (c: CanvasRenderingContext2D, t: string, l: number) => { if (c.measureText(t).width <= l) return t; while (t && c.measureText(`${t}…`).width > l) t = t.slice(0, -1); return `${t.trimEnd()}…`; };

export class Atelier {
  private cache = new Map<string, Page>();
  constructor(private salles: Salle[], private total: number, private echelle: number, private anisotropie: number) {}
  get nombre() { return this.salles.length + 1; }

  page(k: number, cote: 'g' | 'd'): Page {
    const cle = `${k}${cote}`;
    let p = this.cache.get(cle);
    if (p) { this.cache.delete(cle); this.cache.set(cle, p); return p; }
    p = this.composer(k, cote);
    this.cache.set(cle, p);
    while (this.cache.size > 10) { const [vieux, q] = this.cache.entries().next().value!; q.texture.dispose(); this.cache.delete(vieux); }
    return p;
  }
  /** Charge les gravures d'avance : aucune ne doit apparaître en plein tour de page. */
  prevoir() { for (const s of this.salles) charger(s.image.src).catch(() => {}); }
  liberer() { this.cache.forEach((p) => p.texture.dispose()); this.cache.clear(); }

  private composer(k: number, cote: 'g' | 'd'): Page {
    const e = this.echelle, toile = document.createElement('canvas');
    toile.width = Math.round(L * e); toile.height = Math.round(HT * e);
    const c = toile.getContext('2d')!;
    const texture = new THREE.CanvasTexture(toile);
    texture.colorSpace = THREE.SRGBColorSpace; texture.anisotropy = this.anisotropie;
    const zones: Zone[] = [];
    let designee = -1, papier: ImageBitmap | undefined, planche: ImageBitmap | undefined;
    const peindre = () => {
      zones.length = 0;
      c.setTransform(e, 0, 0, e, 0, 0);
      c.globalCompositeOperation = 'source-over';
      c.fillStyle = '#d9c9a5'; c.fillRect(0, 0, L, HT);
      if (papier) { c.save(); if (cote === 'g') { c.translate(L, 0); c.scale(-1, 1); } c.drawImage(papier, 0, 0, L, HT); c.restore(); }
      c.globalCompositeOperation = 'multiply'; c.textBaseline = 'alphabetic';
      if (k === 0) cote === 'g' ? this.titre(c) : this.table(c, zones);
      else cote === 'g' ? this.planche(c, k, zones, planche) : this.salle(c, k, zones);
      const z = zones[designee];
      if (z) {
        const y = (z.y + Math.min(z.h, 0.05) / 2) * HT, s = 0.42;
        c.save(); c.fillStyle = ROUGE;
        if (z.h > 0.2 && !z.aller) { c.strokeStyle = ROUGE; c.lineWidth = 5; c.strokeRect(z.x * L - 9, z.y * HT - 9, z.w * L + 18, z.h * HT + 18); }
        else { c.translate(z.x * L - 200 * s - 14, y - 113.5 * s * 0.5); c.scale(s, s); c.fill(main); }
        c.restore();
      }
      texture.needsUpdate = true;
    };
    peindre();
    const image = k > 0 && cote === 'g' ? charger(this.salles[k - 1].image.src).catch(() => undefined) : undefined;
    const prete = Promise.all([charger('/scene/papier.webp').then((i) => { papier = i; peindre(); }), image?.then((i) => { planche = i; if (i) peindre(); })]);
    return { texture, zones, prete, designer: (n) => { if (n !== designee) { designee = n; peindre(); } } };
  }

  private titre(c: CanvasRenderingContext2D) {
    c.textAlign = 'center'; c.fillStyle = ENCRE;
    const x = L / 2 - 55;
    c.font = `132px ${TITRE}`; c.fillStyle = ROUGE; c.fillText('L’Index', x, 330); c.fillStyle = ENCRE; c.fillText('Noir', x, 466);
    c.font = `italic 46px ${TITRE}`; c.fillText('ou', x, 560);
    c.font = `56px ${TITRE}`; c.fillText('Bibliothèque de l’histoire', x, 656); c.font = `48px ${TITRE}`; c.fillText('de la magie, de la sorcellerie', x, 726); c.font = `41px ${TITRE}`; c.fillText('& de la démonologie,', x, 788);
    c.font = `italic 36px ${TITRE}`; c.fillText('établie d’après les originaux.', x, 850);
    c.save(); c.translate(x - 200 * 0.95, 935); c.scale(1.9, 1.9); c.fill(main); c.restore();
    c.fillRect(150, 1270, 2 * (x - 150), 3); c.fillRect(150, 1277, 2 * (x - 150), 1);
    c.font = `36px ${TITRE}`; c.fillText(`${this.total} documents, treize collections`, x, 1336);
    c.font = `italic 31px ${TITRE}`; c.fillStyle = BRUN; c.fillText('Ce volume est une reconstitution. Les images sont authentiques.', x, 1390);
  }

  private table(c: CanvasRenderingContext2D, zones: Zone[]) {
    c.textAlign = 'left'; c.fillStyle = ENCRE;
    c.font = `78px ${TITRE}`; c.fillText('Table', 215, 236);
    c.fillRect(215, 268, 690, 3); c.fillRect(215, 275, 690, 1);
    this.salles.forEach((s, i) => {
      const y = 350 + i * 80;
      ajuster(c, s.nom, 620, 41); c.fillStyle = i % 2 ? ENCRE : ROUGE; c.textAlign = 'left';
      c.fillText(s.nom, 215, y);
      c.font = `italic 36px ${TITRE}`; c.fillStyle = BRUN; c.textAlign = 'right'; c.fillText(String(i + 1), 905, y);
      c.textAlign = 'left';
      zones.push({ x: 215 / L, y: (y - 46) / HT, w: 690 / L, h: 70 / HT, texte: s.nom, aller: i + 1 });
    });
  }

  private planche(c: CanvasRenderingContext2D, k: number, zones: Zone[], im?: ImageBitmap) {
    const s = this.salles[k - 1], X = 105, Y = 170, l = 700, h = 1100;
    const r = Math.min(l / s.image.l, h / s.image.h), w = s.image.l * r, t = s.image.h * r, x = X + (l - w) / 2, y = Y + (h - t) / 2;
    if (im) { c.globalAlpha = 0.94; c.drawImage(im, x, y, w, t); c.globalAlpha = 1; }
    else { c.fillStyle = 'rgba(80,60,40,.12)'; c.fillRect(x, y, w, t); }
    c.fillStyle = BRUN; c.textAlign = 'center'; c.font = `italic 33px ${TITRE}`;
    lignes(c, s.legende, 700).slice(0, 2).forEach((m, i) => c.fillText(m, X + l / 2, y + t + 62 + i * 42));
    zones.push({ x: x / L, y: y / HT, w: w / L, h: t / HT, texte: s.legende, href: s.image.href });
  }

  private salle(c: CanvasRenderingContext2D, k: number, zones: Zone[]) {
    const s = this.salles[k - 1], X = 215, l = 690;
    c.fillStyle = BRUN; c.textAlign = 'right'; c.font = `italic 34px ${TITRE}`; c.fillText(String(k), X + l, 130);
    c.textAlign = 'left'; c.fillStyle = ENCRE; c.font = `76px ${TITRE}`;
    let y = 230;
    for (const m of lignes(c, s.nom, l)) { c.fillText(m, X, y); y += 80; }
    y += 24;
    // Lettrine sur trois lignes, en rouge comme dans les manuscrits rubriqués.
    c.font = `158px ${TITRE}`; c.fillStyle = ROUGE;
    const lettre = s.intro[0], ret = c.measureText(lettre).width + 18;
    c.fillText(lettre, X - 4, y + 104);
    c.font = `38px ${TEXTE}`; c.fillStyle = ENCRE;
    const t = lignes(c, s.intro.slice(1).trimStart(), l, 3, ret), max = 9;
    t.slice(0, max).forEach((m, i) => { const fin = i === max - 1 && t.length > max; c.fillText(fin ? `${m.replace(/[\s,;:.]+\S*$/, '')}…` : m, X + (i < 3 ? ret : 0), y + 16 + i * 47); });
    y += 16 + Math.min(t.length, max) * 47 + 26;
    c.fillRect(X, y - 22, l, 2);
    for (const en of s.entrees) {
      c.font = `39px ${TITRE}`;
      const t2 = lignes(c, en.t, l).slice(0, 2), haut = t2.length * 41 + 38;
      if (y + haut > 1345) break;
      c.fillStyle = ENCRE; t2.forEach((m, i) => c.fillText(m, X, y + 34 + i * 41));
      c.font = `italic 31px ${TITRE}`; c.fillStyle = BRUN; c.fillText(rogner(c, en.d, l), X, y + 31 + t2.length * 41);
      zones.push({ x: X / L, y: (y - 6) / HT, w: l / L, h: haut / HT, texte: en.t, href: en.href });
      y += haut + 20;
    }
    c.font = `44px ${TITRE}`; c.fillStyle = ROUGE;
    const lien = `Entrer dans la salle`; c.fillText(lien, X, 1420); const w = c.measureText(lien).width; c.fillRect(X, 1430, w, 2);
    c.font = `italic 34px ${TITRE}`; c.fillStyle = BRUN; c.textAlign = 'right'; c.fillText(s.total, X + l, 1420); c.textAlign = 'left';
    zones.push({ x: X / L, y: 1368 / HT, w: l / L, h: 80 / HT, texte: `Entrer dans la salle ${s.nom}`, href: s.href });
  }
}
