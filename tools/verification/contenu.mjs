/** Contrôle le site construit et les données. Lancer après `npm run build`. Sort en erreur si une référence est cassée. */
import { readFileSync, existsSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
const lire = (p) => JSON.parse(readFileSync(p, 'utf8'));
const err = [];
const D = 'dist';
if (!existsSync(D)) { console.error('dist/ absent : lancez npm run build'); process.exit(1); }

const pages = [];
(function va(d) { for (const f of readdirSync(d)) { const p = join(d, f); statSync(p).isDirectory() ? va(p) : f.endsWith('.html') && pages.push(p); } })(D);
const ids = new Map();
const idsDe = (p) => { if (!ids.has(p)) ids.set(p, new Set([...readFileSync(p, 'utf8').matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]))); return ids.get(p); };

const docs = new Map(lire(join(D, 'donnees/documents.json')).map((d) => [d.id, d]));
const nbVues = (d) => (d.iiif ? lire(`public/iiif/${d.iiif}.json`).vues.length : d.planches.length);
let liens = 0;
for (const p of pages) {
  const h = readFileSync(p, 'utf8');
  if (/—/.test(h.replace(/<script[\s\S]*?<\/script>/g, ''))) err.push(`${p} : tiret cadratin`);
  if (/undefined|\[object Object\]|NaN/.test(h.replace(/<(script|style)[\s\S]*?<\/\1>/g, '').replace(/<[^>]+>/g, ''))) err.push(`${p} : valeur technique affichée`);
  if ((h.match(/<h1[\s>]/g) ?? []).length < 1 && !/astro-island/.test(h)) err.push(`${p} : pas de h1`);
  for (const [, brut] of h.matchAll(/\s(?:href|src)="(\/[^"/][^"]*|\/|#[^"]+)"/g)) {
    liens++;
    const u = new URL(brut.replace(/&amp;|&#38;/g, '&'), `http://x/${p.slice(D.length).replace(/\\/g, '/').replace(/index\.html$/, '')}`);
    const f = join(D, decodeURIComponent(u.pathname), u.pathname.endsWith('/') ? 'index.html' : '');
    if (!existsSync(f)) { err.push(`${p} -> ${brut}`); continue; }
    if (u.hash && f.endsWith('.html') && !idsDe(f).has(decodeURIComponent(u.hash.slice(1)))) err.push(`${p} -> ancre ${brut}`);
    if (u.pathname === '/lecteur/' && u.searchParams.has('doc')) {
      const d = docs.get(u.searchParams.get('doc')), v = Number(u.searchParams.get('vue') ?? 1);
      if (!d) err.push(`${p} -> lecteur, document inconnu ${brut}`);
      else if (v < 1 || v > nbVues(d)) err.push(`${p} -> lecteur, vue ${v} hors volume (${nbVues(d)}) ${d.id}`);
    }
  }
}
// Données
const prov = lire('src/data/provenance.json');
for (const [id, d] of docs) {
  if (d.iiif && !prov[d.iiif]) err.push(`${id} : provenance absente`);
  if (!d.droits) err.push(`${id} : droits absents`);
  if (d.source && !d.source.startsWith('https://')) err.push(`${id} : source non https`);
  // La Wellcome a renuméroté des notices : la fiche doit suivre l'adresse relevée par liens.py.
  if (d.source?.includes('wellcomecollection.org') && d.source !== prov[d.iiif]?.page) err.push(`${id} : notice ${d.source}, provenance ${prov[d.iiif]?.page}`);
  for (const r of d.reperes) if (r.vue >= nbVues(d)) err.push(`${id} : repère ${r.vue} hors volume`);
}
for (const [k, p] of Object.entries(lire('src/content/passages.json'))) { const d = docs.get(p.doc); if (!d || p.vue >= nbVues(d)) err.push(`passage ${k} : vue ou document invalide`); if (p.traduction && p.traduction.length !== p.original.length) err.push(`passage ${k} : ${p.original.length} lignes, ${p.traduction.length} traduites`); }
// Tout manuscrit ou imprimé sans passage transcrit a un résumé de son contenu, et aucun document n'a les deux.
const resumes = lire('src/content/resumes.json');
const transcrits = new Set(Object.values(lire('src/content/passages.json')).map((p) => p.doc));
const sansTexte = new Set(['falnama-ali', 'falnama-muhammad', 'manuscrit-thai-divination']); // feuillets peints, décrits par leur fiche
for (const [id, r] of Object.entries(resumes)) {
  const d = docs.get(id);
  if (!d) { err.push(`résumé ${id} : document inconnu`); continue; }
  if (transcrits.has(id)) err.push(`résumé ${id} : le document a un passage transcrit`);
  for (const q of r.parties) if (!d.iiif || q.vue >= nbVues(d)) err.push(`résumé ${id} : vue ${q.vue} hors volume`);
}
const TEXTE = /^type: "(manuscrit|imprimé)"\r?$/m; // le type n'est pas dans l'index publié : on le lit dans la fiche
for (const id of docs.keys()) if (TEXTE.test(readFileSync(`src/content/documents/${id}.md`, 'utf8')) && !transcrits.has(id) && !resumes[id] && !sansTexte.has(id)) err.push(`${id} : ni passage transcrit, ni résumé du contenu`);
for (const [k, s] of Object.entries(lire('src/content/symboles.json'))) { const d = docs.get(s.doc); if (!d || s.vue >= nbVues(d)) err.push(`symbole ${k} : invalide`); }
const im = lire('src/data/images.json');
for (const k of Object.keys(im)) for (const s of ['', '-s']) if (!existsSync(`public/img/${k}${s}.webp`)) err.push(`image absente ${k}${s}`);

// Entités : relations et sources existantes, gravures présentes, aucune graphie attribuée deux fois sans lien déclaré.
const entites = lire('src/content/entites.json');
const sources = lire('src/content/sources.json');
const generees = lire('src/data/entites-illustrations-generees.json');
for (const [cle, dimensions] of Object.entries(generees)) {
  const id = cle.slice(2);
  if (!cle.startsWith('g/') || !entites[id]) err.push(`illustration générée : clé inconnue ${cle}`);
  if (![dimensions.l, dimensions.h, dimensions.ls, dimensions.hs].every((n) => Number.isInteger(n) && n > 0)) err.push(`illustration générée : dimensions invalides ${cle}`);
  for (const suffixe of ['', '-s']) if (!existsSync(`public/img/${cle}${suffixe}.webp`)) err.push(`illustration générée absente ${cle}${suffixe}`);
}
const noms = new Map();
for (const [id, e] of Object.entries(entites)) {
  for (const a of e.attestations) if (!sources[a.source]) err.push(`entité ${id} : source inconnue ${a.source}`);
  for (const r of e.relations ?? []) if (!entites[r.vers]) err.push(`entité ${id} : relation vers ${r.vers}, inexistante`);
  if (e.gravure && !im[`e/${id}`]) err.push(`entité ${id} : gravure absente`);
  const n = e.nom.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  noms.set(n, [...(noms.get(n) ?? []), id]);
}
for (const [n, l] of noms) {
  if (l.length > 1 && !l.every((a) => l.some((b) => a !== b && [...(entites[a].relations ?? []), ...(entites[b].relations ?? [])].some((r) => r.vers === a || r.vers === b)))) err.push(`nom « ${n} » porté par ${l.join(', ')} sans lien déclaré`);
}

// Découpes locales et pièces d'iconographie : entités connues, images présentes.
const choix = lire('tools/collecte/illustrations.json');
for (const [section, prefixe] of [['sceaux', 'e'], ['caracteres', 'e'], ['extraits', 'x']]) for (const id of Object.keys(choix[section])) {
  if (!entites[id]) err.push(`découpe ${section} : entité inconnue ${id}`);
  else if (prefixe === 'e' && entites[id].gravure) err.push(`découpe ${section} : ${id} a une gravure, la clé e/ lui revient`);
  if (!im[`${prefixe}/${id}`]) err.push(`entité ${id} : découpe absente`);
}
for (const cle of Object.keys(choix.sceaux_complements)) {
  if (!entites[cle.slice(2).replace(/-2$/, '')]) err.push(`sceau ${cle} : entité inconnue`);
  if (!im[cle]) err.push(`sceau ${cle} : découpe absente`);
}
for (const [id, pieces] of Object.entries(lire('src/data/entites-iconographie.json'))) {
  if (!entites[id]) err.push(`iconographie : entité inconnue ${id}`);
  for (const p of pieces) {
    if (!['representation','sceau','contexte'].includes(p.type) || !p.legende || !p.credit || !p.droits || Boolean(p.cle) === Boolean(p.fichier)) err.push(`iconographie : pièce invalide ${id}`);
    if (p.cle && (!im[p.cle] || im[p.cle].doc !== p.doc || im[p.cle].vue !== p.vue)) err.push(`iconographie : provenance locale incorrecte ${id} / ${p.cle}`);
  }
}

// Couverture des deux catalogues numérotés : les 72 esprits de la Goetia et les 69 paragraphes de Weyer.
const attestations = Object.values(entites).flatMap((e) => e.attestations);
const couvre = (l, n, quoi) => { l.sort((a, b) => a - b); if (l.length !== n || l.some((v, i) => v !== i + 1)) err.push(`${quoi} : numéros manquants ou en double`); };
couvre(attestations.filter((a) => a.source === 'goetia').map((a) => a.numero), 72, 'Goetia');
couvre(attestations.filter((a) => a.source === 'weyer').flatMap((a) => (a.repere?.match(/§ (\d+)$/) ? [Number(a.repere.split('§ ')[1])] : [])), 69, 'Weyer');
console.log(`${Object.keys(entites).length} entités contrôlées.`);
console.log(`${pages.length} pages, ${liens} liens internes, ${docs.size} documents, ${Object.keys(im).length + Object.keys(generees).length} images contrôlés.`);
if (err.length) { console.error(`${err.length} défauts :\n${[...new Set(err)].slice(0, 60).join('\n')}`); process.exit(1); }
console.log('Aucune référence cassée.');
