/** Produit les captures de docs/captures. Usage : npm run preview dans un terminal, npm run captures dans un autre. */
import { chromium } from 'playwright';
import { mkdir } from 'node:fs/promises';
const SITE = process.env.SITE ?? 'http://localhost:4321', DOSSIER = 'docs/captures';
await mkdir(DOSSIER, { recursive: true });
const nav = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const BUREAU = { viewport: { width: 1440, height: 900 } }, TEL = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
const prendre = (p, nom) => p.screenshot({ path: `${DOSSIER}/${nom}.jpg`, type: 'jpeg', quality: 84 });
const etat = (p, e) => p.waitForFunction((v) => document.querySelector('#grimoire').dataset.etat === v, e, { timeout: 40000 });
const page = async (o) => (await nav.newContext(o)).newPage();
const livre = async (o, s) => {
  const p = await page(o); await p.goto(SITE + '/'); await etat(p, 'clos'); await p.waitForTimeout(6500); await prendre(p, `accueil-clos-${s}`);
  await (s === 'telephone' ? p.tap('[data-ouvrir]') : p.click('[data-ouvrir]')); await p.waitForTimeout(2200); await prendre(p, `accueil-ouverture-${s}`); await etat(p, 'ouvert'); await p.waitForTimeout(1500); await prendre(p, `accueil-table-${s}`);
  await p.locator('.pupitre select').selectOption('6'); await p.waitForTimeout(3200); await p.mouse.move(5, 5); await prendre(p, `accueil-salle-${s}`);
};
const vues = [['bibliotheque', '/#collections'], ['collection', '/collections/alchimie-hermetisme/'], ['fiche', '/documents/clavis-inferni/'], ['dossier', '/dossiers/les-diables-de-loudun/'], ['entites', '/entites/'], ['entite', '/entites/bael/'], ['lecteur', '/lecteur/?doc=de-praestigiis-daemonum&vue=465'], ['comparer', '/comparer/?a=de-occulta-philosophia&va=166&b=the-magus&vb=175'], ['atlas', '/atlas/?lieu=loudun'], ['chronologie', '/chronologie/'], ['relations', '/relations/'], ['recherche', '/recherche/?q=pentacle'], ['symboles', '/symboles/'], ['carnet', '/carnet/']];
const simple = async (o, s) => Promise.all(vues.map(async ([n, u]) => {
  const p = await page({ ...o, reducedMotion: 'reduce' }); await p.goto(SITE + u); await p.waitForTimeout(/lecteur|comparer/.test(u) ? 9000 : 2500);
  if (n === 'comparer') await p.evaluate(() => document.querySelector('.comparer .outils')?.scrollIntoView());
  await prendre(p, `${n}-${s}`); await p.close();
}));
await livre(BUREAU, 'ordinateur'); await livre(TEL, 'telephone');
await simple(BUREAU, 'ordinateur'); await simple(TEL, 'telephone');
await nav.close();
