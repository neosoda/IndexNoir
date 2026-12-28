/**
 * Actionne chaque commande du site dans un vrai navigateur et contrôle son effet.
 * Usage : npm run build && npm run preview, puis npm run parcours [-- motif]
 * Emploie Google Chrome installé sur le poste. SITE change l'adresse testée.
 */
import { chromium } from 'playwright';
import { readFile } from 'node:fs/promises';

const SITE = process.env.SITE ?? 'http://localhost:4321';
const motif = process.argv[2] ? new RegExp(process.argv[2], 'i') : null;
const nav = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const bilan = [];
const vrai = (c, m) => { if (!c) throw new Error(m); };
const BUREAU = { viewport: { width: 1440, height: 900 } };
const TELEPHONE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
const CALME = { reducedMotion: 'reduce' };

/** Un essai = un contexte neuf, donc un carnet vide. Toute erreur de console fait échouer l'essai. */
const essais = [];
const essai = (nom, options, corps) => { if (!motif || motif.test(nom)) essais.push({ nom, options, corps }); };
const etat = (p, e, delai = 30000) => p.waitForFunction((v) => document.querySelector('#grimoire')?.dataset.etat === v, e, { timeout: delai });
/** Une image du serveur IIIF, tuile ou page, est réellement arrivée (les vignettes de 120 px ne comptent pas). */
const guetter = (p) => { const recues = []; p.on('response', (r) => { const m = r.url().match(/\/(full|\d+,\d+,\d+,\d+)\/!?(\d*),(\d*)\/0\/\w+\.(jpg|webp|png)/); if (m && r.ok() && Math.max(+m[2], +m[3]) > 200) recues.push(r.url()); }); return recues; };
const chargee = async (p, recues, n = 1) => { const fin = Date.now() + 30000; while (recues.length < n) { if (Date.now() > fin) throw new Error(`images IIIF reçues : ${recues.length} sur ${n}`); await p.waitForTimeout(100); } };

essai('grimoire, souris', BUREAU, async (p) => {
  await p.goto(SITE + '/'); await etat(p, 'clos');
  await p.click('[data-ouvrir]'); await etat(p, 'ouvert');
  const choix = p.locator('.pupitre select');
  await p.click('.pupitre >> text=Suivante'); await p.waitForFunction(() => document.querySelector('.pupitre select').value === '1');
  await p.waitForFunction(() => !document.querySelector('.pupitre button').disabled);
  await p.click('.pupitre >> text=Précédente'); await p.waitForFunction(() => document.querySelector('.pupitre select').value === '0');
  await p.waitForTimeout(1800);
  await choix.selectOption('6'); await p.waitForFunction(() => /alchimie/.test(document.querySelector('.pupitre .bouton-plein')?.href ?? ''));
  await p.waitForTimeout(2200);
  await p.click('.pupitre >> text=Refermer'); await etat(p, 'clos');
});
essai('grimoire, clic dans la page', BUREAU, async (p) => {
  await p.goto(SITE + '/'); await etat(p, 'clos'); await p.click('[data-ouvrir]'); await etat(p, 'ouvert'); await p.waitForTimeout(600);
  // La page droite porte la table : on cherche une zone sensible en balayant la colonne des titres.
  let y = 0; for (let k = 170; k < 460 && !y; k += 12) { await p.mouse.move(850, k); await p.waitForTimeout(60); if (await p.evaluate(() => document.body.style.cursor === 'pointer')) y = k; }
  vrai(y, 'aucune zone sensible sous le curseur'); await p.mouse.click(850, y);
  await p.waitForFunction(() => document.querySelector('.pupitre select').value !== '0', null, { timeout: 6000 });
  await p.waitForTimeout(2300); await p.click('.pupitre .bouton-plein'); await p.waitForURL('**/collections/**');
});
essai('grimoire, gestes pressés', BUREAU, async (p) => {
  await p.goto(SITE + '/'); await etat(p, 'clos'); await p.click('[data-ouvrir]'); await etat(p, 'ouvert');
  vrai(await p.evaluate(() => document.activeElement?.matches('[data-suivante]')), 'le focus ne suit pas le livre');
  const suivante = p.locator('[data-suivante]'); for (let i = 0; i < 3; i++) { await suivante.click(); await p.waitForTimeout(120); }
  await p.waitForFunction(() => document.querySelector('.pupitre select').value === '3'); await p.waitForTimeout(1800);
  await suivante.click(); await p.waitForTimeout(250); await p.click('.pupitre >> text=Refermer'); await etat(p, 'clos');
  await p.click('[data-ouvrir]'); await etat(p, 'ouvert'); vrai(await p.locator('.pupitre select').inputValue() === '0', 'le livre ne rouvre pas à la table');
});
essai('grimoire, clavier', BUREAU, async (p) => {
  await p.goto(SITE + '/'); await etat(p, 'clos');
  await p.keyboard.press('Tab'); vrai(/contenu/i.test(await p.evaluate(() => document.activeElement.textContent)), 'le premier arrêt n’est pas le lien d’évitement');
  await p.focus('[data-ouvrir]'); await p.keyboard.press('Enter'); await etat(p, 'ouvert');
  await p.focus('.miroir button'); await p.keyboard.press('Enter'); await p.waitForFunction(() => document.querySelector('.pupitre select').value === '1'); await p.waitForTimeout(2300);
  vrai(await p.locator('.miroir a').count() > 2, 'le contenu de la page n’est pas offert au clavier');
  await p.keyboard.press('Escape'); await etat(p, 'clos');
});
essai('grimoire, téléphone', TELEPHONE, async (p) => {
  await p.goto(SITE + '/'); await etat(p, 'clos'); await p.tap('[data-ouvrir]'); await etat(p, 'ouvert');
  const b = await p.locator('.pupitre nav').boundingBox(); vrai(b.y + b.height <= 844 && b.height < 130, `barre trop haute (${Math.round(b.height)} px)`);
  await p.tap('.pupitre >> text=Suivante'); await p.waitForFunction(() => document.querySelector('.pupitre select').value === '1');
});
essai('accueil sans animation', { ...BUREAU, ...CALME }, async (p) => {
  await p.goto(SITE + '/'); await etat(p, 'image'); vrai(!(await p.locator('#grimoire canvas').count()), 'la scène 3D tourne malgré la préférence');
  vrai(await p.locator('#grimoire .titre').evaluate((e) => +getComputedStyle(e).opacity) > 0.95, 'titre estompé');
  await p.click('#grimoire a.bouton'); await p.waitForURL('**/#collections'); await p.locator('#collections a').first().click(); await p.waitForURL('**/collections/**');
});
essai('accueil sans WebGL', BUREAU, async (p) => {
  await p.addInitScript(() => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, ...a) { return /webgl/.test(t) ? null : g.call(this, t, ...a); }; });
  await p.goto(SITE + '/'); await etat(p, 'image'); vrai(await p.locator('#grimoire .titre').isVisible(), 'titre absent');
});
essai('sommaire', { ...BUREAU, ...CALME }, async (p) => {
  await p.goto(SITE + '/methode/'); await p.click('.ouvre-sommaire'); vrai(await p.locator('#sommaire').evaluate((d) => d.open), 'fermé');
  await p.keyboard.press('Escape'); vrai(!(await p.locator('#sommaire').evaluate((d) => d.open)), 'Échap sans effet');
  await p.click('.ouvre-sommaire'); await p.click('#sommaire button'); vrai(!(await p.locator('#sommaire').evaluate((d) => d.open)), 'Fermer sans effet');
  await p.click('.ouvre-sommaire'); await p.click('#sommaire a[href="/atlas/"]'); await p.waitForURL('**/atlas/');
});
essai('sommaire, téléphone', { ...TELEPHONE, ...CALME }, async (p) => {
  await p.goto(SITE + '/collections/'); await p.tap('.ouvre-sommaire'); await p.tap('#sommaire a[href="/glossaire/"]'); await p.waitForURL('**/glossaire/');
});
essai('filtres de collection', { ...BUREAU, ...CALME }, async (p) => {
  await p.goto(SITE + '/collections/grimoires-manuscrits/');
  const n = () => p.evaluate(() => [...document.querySelectorAll('main li')].filter((e) => e.offsetParent && e.querySelector('a[href^="/documents/"]')).length);
  const tous = await n(); const s = p.locator('main form select').first(); await s.selectOption({ index: 1 }); vrai(await n() < tous, 'le filtre ne réduit rien');
  await p.click('text=Effacer les filtres'); await p.waitForTimeout(100); vrai(await n() === tous, 'effacer ne rétablit pas la liste');
  await p.check('[name=lisible]'); const l = await n(); vrai(l > 0 && l < tous, 'filtre transcription');
  const avant = await p.locator('main li a[href^="/documents/"]').first().getAttribute('href'); await p.uncheck('[name=lisible]'); await p.locator('[name=ordre]').selectOption({ index: 1 });
  vrai(await p.locator('main li a[href^="/documents/"]').first().getAttribute('href') !== avant || tous < 2, 'ordre sans effet');
});
essai('filtres des entités', { ...BUREAU, ...CALME }, async (p) => {
  await p.goto(SITE + '/entites/'); const n = () => p.evaluate(() => [...document.querySelectorAll('main li')].filter((e) => e.offsetParent && e.querySelector('a[href^="/entites/"]')).length);
  const t = await n(); await p.fill('[name=nom]', 'stolas'); await p.waitForTimeout(200); vrai(await n() === 1, 'nom'); await p.fill('[name=nom]', 'zzz'); await p.waitForTimeout(200); vrai(await n() === 0 && /aucun/i.test(await p.locator('main').innerText()), 'état vide');
  await p.click('main button[type=reset]'); await p.waitForTimeout(200); vrai(await n() === t, 'effacer'); await p.selectOption('[name=source]', { index: 1 }); vrai(await n() < t, 'source');
  await p.goto(SITE + '/entites/?source=arbatel'); await p.waitForTimeout(200); vrai(await n() === 7, 'filtre par adresse');
});
essai('lecteur IIIF', BUREAU, async (p) => {
  const r = guetter(p);
  await p.goto(SITE + '/lecteur/?doc=clavicules-rabbi-salomon&vue=33'); await chargee(p, r);
  await p.waitForSelector('#volet >> text=JEHOVA');
  await p.click('.lecteur >> text=Suivante'); await p.waitForURL(/vue=34/); await p.click('.lecteur >> text=Précédente'); await p.waitForURL(/vue=33/);
  for (const t of ['Agrandir', 'Réduire', 'Page entière', 'Pivoter']) await p.click(`.outils >> text=${t}`);
  await p.click('.outils >> text=Vignettes'); vrai(!(await p.locator('.bande').count()), 'vignettes'); await p.click('.outils >> text=Vignettes');
  await p.fill('.numero input', '5'); await p.press('.numero input', 'Enter'); await p.waitForURL(/vue=5/);
  await p.click('#o-reperes'); await p.locator('#volet .reperes button').nth(2).click(); await p.waitForURL(/vue=(53|101|169)/);
  await p.click('#o-notice'); await p.locator('#volet input[type=range]').first().fill('150'); await p.click('text=Image d’origine'); vrai(await p.locator('#volet input[type=range]').first().inputValue() === '100', 'contraste');
  await p.fill('#volet textarea', 'Essai de note'); await p.click('#volet button[type=submit]'); await p.waitForSelector('#volet >> text=Note enregistrée');
  await p.goto(SITE + '/carnet/'); await p.waitForSelector('text=Essai de note');
});
essai('texte et traduction', BUREAU, async (p) => {
  await p.goto(SITE + '/lecteur/?doc=de-praestigiis-daemonum&vue=465'); await p.waitForSelector('.trad');
  await p.click('.regards >> text=Original'); vrai(!(await p.locator('.trad').count()), 'original'); await p.click('.regards >> text=Traduction'); vrai(!(await p.locator('#volet [lang=la]').count()), 'traduction');
  await p.click('.regards >> text=Les deux'); vrai(await p.locator('.trad').count() && await p.locator('#volet [lang=la]').count(), 'les deux');
});
essai('page, résumé du contenu', BUREAU, async (p) => {
  const r = guetter(p); await p.goto(SITE + '/documents/directorium-inquisitorum/');
  vrai(/Eymerich/.test(await p.locator('section.contenu').innerText()) && !/\*/.test(await p.locator('section.contenu').innerText()), 'texte du résumé');
  await p.click('section.contenu >> text=Troisième partie'); await p.waitForURL(/doc=directorium-inquisitorum&vue=463/); await chargee(p, r);
});
essai('lecteur, téléphone', TELEPHONE, async (p) => { const r = guetter(p); await p.goto(SITE + '/lecteur/?doc=mutus-liber&vue=9'); await chargee(p, r); await p.tap('.lecteur >> text=Suivante'); await p.waitForURL(/vue=10/); });
essai('manifeste externe', BUREAU, async (p) => {
  const r = guetter(p);
  await p.goto(SITE + '/lecteur/'); await p.fill('input[type=search]', 'agrippa'); await p.waitForTimeout(200); vrai(await p.locator('main a, main li button').count() > 0, 'recherche');
  await p.fill('input[type=url]', 'https://iiif.wellcomecollection.org/presentation/v2/b22006795'); await p.click('text=Ouvrir le manifeste'); await chargee(p, r);
});
essai('manifeste en erreur', BUREAU, async (p, x) => { x.tolere = true; await p.goto(SITE + '/lecteur/?doc=inexistant'); await p.waitForSelector('text=/Choisir un (autre )?document/'); });
essai('comparaison', BUREAU, async (p) => {
  const r = guetter(p);
  await p.goto(SITE + '/comparer/?a=clavicules-rabbi-salomon&va=33&b=key-of-solomon-mathers&vb=8'); await chargee(p, r, 2);
  await p.click('text=Échanger'); await p.waitForURL(/a=key-of-solomon/); await p.click('text=Mouvements liés'); vrai(await p.locator('text=Mouvements liés').getAttribute('aria-pressed') === 'false', 'liaison');
  await p.click('.comparer >> text=Agrandir'); await p.click('.comparer >> text=Pages entières'); await p.locator('.comparer button:has-text("Suivante")').first().click(); await p.waitForURL(/va=9/);
});
essai('atlas', { ...BUREAU, ...CALME }, async (p) => {
  await p.goto(SITE + '/atlas/'); await p.waitForFunction(() => !document.querySelector('.attente')); const n = () => p.locator('.leaflet-marker-icon').evaluateAll((l) => l.filter((e) => e.offsetParent && getComputedStyle(e).display !== 'none').length);
  const t = await n(); await p.click('[data-nature] >> nth=1'); await p.waitForTimeout(150); vrai(await n() < t, 'filtre'); await p.click('[data-nature] >> nth=1');
  await p.click('.index button:has-text("Loudun")'); vrai(/Loudun/.test(await p.locator('#fiche h2').innerText()), 'index'); await p.click('.leaflet-control-zoom-out'); await p.waitForTimeout(300);
  await p.locator('.leaflet-marker-icon[title="Paris"]').dispatchEvent('click'); vrai(/Paris/.test(await p.locator('#fiche h2').innerText()), 'marqueur');
});
essai('chronologie', { ...BUREAU, ...CALME }, async (p) => {
  await p.goto(SITE + '/chronologie/'); const n = () => p.evaluate(() => [...document.querySelectorAll('.liste li')].filter((e) => e.offsetParent).length); const t = await n(); await p.click('[data-theme] >> nth=0'); vrai(await n() < t, 'thème'); await p.click('[data-theme] >> nth=0');
  await p.locator('.voie .pt').nth(5).hover(); vrai(!/Chaque trait/.test(await p.locator('.lecture').innerText()), 'survol'); await p.locator('.voie .pt').nth(5).click(); vrai(/#e/.test(p.url()), 'ancre');
});
essai('graphe', { ...BUREAU, ...CALME }, async (p) => {
  await p.goto(SITE + '/relations/'); await p.waitForFunction(() => !document.querySelector('.attente')); await p.fill('#aller', 'Johann Weyer'); await p.press('#aller', 'Enter'); await p.waitForSelector('#info:not([hidden])'); vrai(/Weyer/.test(await p.locator('#info').innerText()), 'fiche');
  await p.click('#tout'); vrai(await p.locator('#info').isHidden(), 'tout le réseau'); await p.check('#entites'); await p.click('summary'); vrai(await p.locator('details li').first().isVisible(), 'texte');
});
essai('recherche', { ...BUREAU, ...CALME }, async (p) => {
  await p.goto(SITE + '/recherche/'); await p.fill('#q', 'pentacle'); await p.waitForSelector('main mark'); vrai(/q=pentacle/.test(p.url()), 'adresse'); await p.waitForTimeout(400); const b = await p.locator('#res a').first().boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await p.waitForURL((u) => !u.pathname.startsWith('/recherche'));
  for (const m of ['zzxqwk', 'bitcoin', 'téléphone']) { await p.goto(SITE + '/recherche/?q=' + m); await p.waitForSelector('text=/Rien pour/'); }
  for (const m of ['sorcières', 'demonologie', 'Eichstädt', 'sceau de Salomon', 'œuvre']) { await p.goto(SITE + '/recherche/?q=' + m); await p.waitForSelector('main mark'); }
});
essai('recherche, saisie avant le script', { ...BUREAU, ...CALME }, async (p) => {
  await p.route('**/*.js', async (r) => { await new Promise((f) => setTimeout(f, 700)); await r.continue(); });
  await p.goto(SITE + '/recherche/', { waitUntil: 'commit' }); await p.fill('#q', 'pentacle'); await p.waitForSelector('main mark');
});
essai('carnet et export', { ...BUREAU, ...CALME, acceptDownloads: true, permissions: ['clipboard-read', 'clipboard-write'] }, async (p) => {
  await p.goto(SITE + '/documents/malleus-maleficarum/');
  await p.click('[data-format=copie]'); await p.waitForTimeout(200); vrai(/Marteau|Malleus/.test(await p.evaluate(() => navigator.clipboard.readText())), 'copie');
  const tel = async (s) => { const [d] = await Promise.all([p.waitForEvent('download'), p.click(s)]); return readFile(await d.path(), 'utf8'); };
  vrai(/@\w+\{/.test(await tel('[data-format=bibtex]')), 'BibTeX'); vrai(/TY  - /.test(await tel('[data-format=ris]')), 'RIS');
  await p.click('.favori'); await p.waitForSelector('.favori[aria-pressed=true]'); await p.click('.ouvre'); await p.fill('#note-rapide', 'À relire'); await p.click('.carnet button[type=submit]'); await p.waitForSelector('text=Note enregistrée');
  await p.goto(SITE + '/carnet/'); await p.waitForSelector('text=À relire'); await p.click('text=Corriger'); await p.locator('main form textarea').last().fill('Relu'); await p.locator('main form >> text=/^Enregistrer$/').click(); await p.waitForSelector('text=Relu');
  vrai(/@/.test(await tel('main >> text=BibTeX')), 'bibliographie'); const sauvegarde = await tel('text=Exporter le carnet'); vrai(JSON.parse(sauvegarde), 'export');
  await p.click('text=Retirer'); await p.click('text=Supprimer'); await p.waitForFunction(() => !/Relu/.test(document.querySelector('main').innerText));
  await p.setInputFiles('input[type=file]', { name: 'carnet.json', mimeType: 'application/json', buffer: Buffer.from(sauvegarde) }); await p.waitForSelector('text=Relu');
});
essai('page absente', { ...BUREAU, ...CALME }, async (p, x) => { x.tolere = true; const r = await p.goto(SITE + '/nulle-part/'); vrai(r.status() === 404 && await p.locator('main a').count() > 0, 'pas de page 404'); });

/** Chaque gabarit, aux deux largeurs : débordement, cibles tactiles et contraste des textes. */
const GABARITS = ['/', '/collections/', '/collections/alchimie-hermetisme/', '/documents/malleus-maleficarum/', '/documents/index-1564/', '/personnages/', '/personnages/weyer/', '/entites/', '/entites/bael/', '/entites/erlik/', '/entites/corpus/', '/entites/corpus/goetia/', '/entites/galerie/', '/symboles/', '/glossaire/', '/dossiers/', '/dossiers/les-diables-de-loudun/', '/lecteur/', '/comparer/', '/atlas/', '/chronologie/', '/relations/', '/recherche/', '/carnet/', '/methode/', '/credits/'];
for (const [nom, o] of [['ordinateur', BUREAU], ['téléphone', TELEPHONE], ['petit téléphone', { ...TELEPHONE, viewport: { width: 320, height: 640 } }], ['tablette', { ...TELEPHONE, viewport: { width: 820, height: 1180 } }]])
  essai(`gabarits, ${nom}`, { ...o, ...CALME }, async (p, x) => {
    const fautes = [];
    for (const u of GABARITS) {
      const r = await p.goto(SITE + u); if (!r.ok()) { x.erreurs.length = 0; if (u !== '/documents/index-1564/') fautes.push(`${u} ${r.status()}`); continue; }
      const f = await p.evaluate((tactile) => {
        const l = []; const w = document.documentElement.clientWidth; const d = document.documentElement.scrollWidth - w; if (d > 0) l.push(`déborde de ${d}px`);
        const lum = ([r, g, b]) => { const c = [r, g, b].map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
        const n = (c) => (c.match(/[\d.]+/g) ?? []).map(Number); const vu = new Set();
        for (const e of document.querySelectorAll('main *, footer *, header *')) {
          const t = [...e.childNodes].some((c) => c.nodeType === 3 && c.textContent.trim()); if (!t || !e.offsetParent || e.closest('#grimoire, svg, .ouverture, :disabled')) continue;
          const s = getComputedStyle(e); if (!/^rgb/.test(s.color)) continue; let q = e, fond = null; while (q && !fond) { const c = n(getComputedStyle(q).backgroundColor); if (c.length === 3 || c[3] > 0.95) fond = c; else if (c[3] > 0) break; q = q.parentElement; } if (!fond) continue;
          const a = lum(n(s.color)), b = lum(fond), k = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05), px = parseFloat(s.fontSize), min = px >= 24 ? 3 : 4.5;
          if (k < min && !vu.has(e.className + e.tagName)) { vu.add(e.className + e.tagName); l.push(`contraste ${k.toFixed(1)} ${e.tagName}.${e.className} « ${e.textContent.trim().slice(0, 24)} »`); }
        }
        if (tactile) for (const e of document.querySelectorAll('button, select, input:not([type=checkbox]):not([type=range]):not([type=file]), a.bouton')) { const b = e.getBoundingClientRect(); if (b.width && b.height < 43.5 && e.offsetParent && !vu.has('t' + e.className)) { vu.add('t' + e.className); l.push(`cible ${Math.round(b.height)}px ${e.tagName}.${e.className} « ${e.textContent.trim().slice(0, 20)} »`); } }
        for (const i of document.querySelectorAll('img')) if (i.complete && !i.naturalWidth && i.src) l.push('image vide ' + i.src);
        return l;
      }, !!o.hasTouch);
      if (f.length) fautes.push(`${u}\n      ${f.join('\n      ')}`);
    }
    vrai(!fautes.length, '\n    ' + fautes.join('\n    '));
  });

let i = 0;
const ouvrier = async () => {
  while (i < essais.length) {
    const e = essais[i++]; const c = await nav.newContext(e.options); c.setDefaultTimeout(15000); const p = await c.newPage(); const x = { erreurs: [], tolere: false }; const t = Date.now();
    p.on('pageerror', (m) => x.erreurs.push('exception ' + m.message)); p.on('console', (m) => m.type() === 'error' && x.erreurs.push(m.text().slice(0, 200)));
    let faute = ''; try { await e.corps(p, x); if (x.erreurs.length && !x.tolere) faute = 'console : ' + x.erreurs.slice(0, 3).join(' | '); } catch (m) { faute = String(m.message).split('\nCall log')[0]; }
    bilan.push(!faute); console.log(`${faute ? 'ÉCHEC ' : 'BON   '} ${e.nom} (${((Date.now() - t) / 1000).toFixed(1)} s)${faute ? ' : ' + faute : ''}`); await c.close();
  }
};
await Promise.all(Array.from({ length: 6 }, ouvrier));
await nav.close();
console.log(`${bilan.filter(Boolean).length} essais réussis sur ${bilan.length}.`);
process.exit(bilan.every(Boolean) ? 0 : 1);
