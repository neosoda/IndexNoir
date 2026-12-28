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
// Entités : preuves documentaires, anciennes notices et couverture de la Goetia.
const entites = lire('src/content/entites.json');
const numeros = [];
for (const [id, e] of Object.entries(entites)) {
  if (!e.sources?.length || !e.categorie || !e.traditions?.length || !e.periodes?.length) err.push(`entité ${id} : classification ou source absente`);
  if ((e.notice === undefined) !== (e.vue === undefined)) err.push(`entité ${id} : notice/vue incomplète`);
  if (e.gravure && e.vue === undefined) err.push(`entité ${id} : gravure sans vue`);
  if (e.goetia) numeros.push(e.goetia.numero);
  for (const s of e.sources ?? []) {
    const d = docs.get(s.doc);
    if (!d || (s.vue !== undefined && (s.vue < 0 || s.vue >= nbVues(d)))) err.push(`entité ${id} : référence ${s.doc} invalide`);
    if (s.url && !s.url.startsWith('https://')) err.push(`entité ${id} : URL de source non HTTPS`);
  }
}
const weyerNumeros = Object.values(entites).flatMap(e => (e.sources ?? []).filter(s => s.doc === 'de-praestigiis-daemonum' && /^Pseudomonarchia daemonum, § \d+$/.test(s.repere)).map(s => Number(s.repere.split('§ ')[1]))).sort((a,b) => a-b);
if (weyerNumeros.length !== 69 || weyerNumeros.some((n,i) => n !== i+1)) err.push('Weyer : références manquantes ou en double');
for (const [id,e] of Object.entries(entites)) for (const r of e.relations ?? []) if (r.vers.startsWith('entites/') && !entites[r.vers.slice(8)]) err.push(`entité ${id} : cible inexistante ${r.vers}`);
// Iconographie : toute référence locale doit exister ; les titres Commons sont des fichiers nommés.
const iconographie = lire('src/data/entites-iconographie.json');
const imagesEntites = lire('src/data/images.json');
for (const [id, pieces] of Object.entries(iconographie)) {
  if (!entites[id]) err.push(`iconographie : entité inconnue ${id}`);
  for (const p of pieces) {
    if (!['representation','sceau','contexte'].includes(p.type) || !p.legende || !p.credit || !p.droits || Boolean(p.cle) === Boolean(p.fichier)) err.push(`iconographie : pièce invalide ${id}`);
    if (p.cle && (!imagesEntites[p.cle] || imagesEntites[p.cle].doc !== p.doc || imagesEntites[p.cle].vue !== p.vue)) err.push(`iconographie : provenance locale incorrecte ${id} / ${p.cle}`);
    if (p.fichier && !/\.(png|jpe?g)$/i.test(p.fichier)) err.push(`iconographie : titre Commons invalide ${id}`);
  }
}
for (const [id,e] of Object.entries(entites)) if (e.goetia && ![`e/${id}`, `s/${id}`].some(k => imagesEntites[k]?.doc === 'goetia-1916')) err.push(`Goetia : sceau absent ${id}`);
numeros.sort((a,b) => a-b);
if (numeros.length !== 72 || numeros.some((n,i) => n !== i+1)) err.push('Goetia : numéros manquants ou en double');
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
const choix = lire('tools/collecte/illustrations.json');
for (const [section, prefixe] of [['sceaux', 'e'], ['caracteres', 'e'], ['extraits', 'x']]) for (const id of Object.keys(choix[section])) {
  if (!entites[id]) err.push(`découpe ${section} : entité inconnue ${id}`);
  if (!im[`${prefixe}/${id}`]) err.push(`entité ${id} : découpe absente`);
}
for (const cle of Object.keys(choix.sceaux_complements)) {
  if (!entites[cle.slice(2).replace(/-2$/, '')]) err.push(`sceau ${cle} : entité inconnue`);
  if (!im[cle]) err.push(`sceau ${cle} : découpe absente`);
}
for (const k of Object.keys(im)) for (const s of ['', '-s']) if (!existsSync(`public/img/${k}${s}.webp`)) err.push(`image absente ${k}${s}`);

console.log(`${pages.length} pages, ${liens} liens internes, ${docs.size} documents, ${Object.keys(im).length} images contrôlés.`);
if (err.length) { console.error(`${err.length} défauts :\n${[...new Set(err)].slice(0, 60).join('\n')}`); process.exit(1); }
console.log('Aucune référence cassée.');
