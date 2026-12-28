import type OpenSeadragon from 'openseadragon';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Visionneuse } from './Visionneuse';
import { adresse, chargerDocs, chargerManifeste, chargerPassages, chargerVues, useCharge, vignette, type Passage } from './donnees';
import { enregistrerNote } from '@/scripts/carnet';

const lireAdresse = () => { const q = new URLSearchParams(location.search); return { doc: q.get('doc') ?? '', manifest: q.get('manifest') ?? '', vue: Math.max(1, Number(q.get('vue')) || 1) }; };

export default function Lecteur() {
  const docs = useCharge(chargerDocs, []);
  const [choix, setChoix] = useState(lireAdresse);
  const doc = docs.v?.find((d) => d.id === choix.doc);
  const ouvert = useCharge(async () => {
    if (choix.manifest) return { ...(await chargerManifeste(choix.manifest)), passages: [] as Passage[] };
    if (!doc) return undefined;
    const [vues, passages] = await Promise.all([chargerVues(doc), chargerPassages(doc)]);
    return { titre: doc.titre, vues, passages };
  }, [doc?.id, choix.manifest]);
  const viewer = useRef<OpenSeadragon.Viewer | null>(null);
  const [volet, setVolet] = useState<'reperes' | 'texte' | 'notice'>('reperes');
  const [bande, setBande] = useState(() => window.matchMedia('(min-width: 64rem)').matches);
  const [regard, setRegard] = useState<'deux' | 'original' | 'traduction'>('deux');
  const [contraste, setContraste] = useState(100);
  const [clarte, setClarte] = useState(100);
  const [note, setNote] = useState('');
  const [dit, setDit] = useState('');
  const bandeRef = useRef<HTMLOListElement>(null);

  const vues = ouvert.v?.vues ?? [];
  const n = Math.min(choix.vue, Math.max(vues.length, 1));
  const passages = ouvert.v?.passages ?? [];
  const ici = passages.filter((p) => p.vue === n - 1);

  const aller = useCallback((x: number) => setChoix((c) => { const vue = Math.min(Math.max(1, x), vues.length || 1); adresse({ vue: String(vue) }); return { ...c, vue }; }), [vues.length]);
  const ouvrir = (id: string) => { setChoix({ doc: id, manifest: '', vue: 1 }); adresse({ doc: id || undefined, manifest: undefined, vue: undefined }); setVolet('reperes'); };

  useEffect(() => { document.title = ouvert.v ? `${ouvert.v.titre}, vue ${n} | L'Index Noir` : "Lecteur de manuscrits | L'Index Noir"; }, [ouvert.v, n]);
  useEffect(() => { if (ici.length) setVolet('texte'); /* une vue transcrite montre son texte */ }, [ouvert.v, n]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const t = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea, select, dialog')) return;
      if (e.key === 'PageDown') { e.preventDefault(); aller(n + 1); }
      if (e.key === 'PageUp') { e.preventDefault(); aller(n - 1); }
    };
    addEventListener('keydown', t);
    return () => removeEventListener('keydown', t);
  }, [n, aller]);
  useEffect(() => {
    const l = bandeRef.current, el = l?.querySelector<HTMLElement>('[aria-current]');
    if (l && el) l.scrollTo({ top: el.offsetTop - l.clientHeight / 2 + el.clientHeight / 2, left: el.offsetLeft - l.clientWidth / 2 });
  }, [n, bande, ouvert.v]);

  if (docs.err) return <div className="cadre avis"><h1>Lecteur de manuscrits</h1><p>La liste des documents n’a pas pu être chargée. Vérifiez la connexion, puis rechargez la page.</p></div>;

  if (!choix.doc && !choix.manifest) return <Choisir docs={docs.v ?? []} enCours={docs.enCours} ouvrir={ouvrir} externe={(m) => { setChoix({ doc: '', manifest: m, vue: 1 }); adresse({ manifest: m, doc: undefined, vue: undefined }); }} />;
  if (docs.v && choix.doc && !doc) return <div className="cadre avis"><h1>Document introuvable</h1><p>Aucun document ne porte l’identifiant « {choix.doc} ».</p><button className="bouton" onClick={() => ouvrir('')}>Choisir un document</button></div>;
  if (ouvert.err) return <div className="cadre avis"><h1>Ouverture impossible</h1><p>{choix.manifest ? `Le manifeste n’a pas pu être lu. L’adresse est inexacte, ou l’établissement refuse les demandes venues d’un autre site.` : 'La liste des vues n’a pas pu être chargée. Rechargez la page.'}</p><button className="bouton" onClick={() => ouvrir('')}>Choisir un autre document</button></div>;

  return (
    <div className={`lecteur${bande ? ' avec-bande' : ''}`}>
      <h1 className="sr">{ouvert.v?.titre ?? 'Lecteur de manuscrits'}, vue {n}</h1>
      <div className="barre-doc outil">
        <label><span className="sr">Document ouvert</span>
          <select className="champ" value={choix.doc} onChange={(e) => ouvrir(e.target.value)}>
            {choix.manifest && <option value="">{ouvert.v?.titre ?? 'Document externe'}</option>}
            {!choix.manifest && <option value="">Fermer et choisir…</option>}
            {docs.v?.map((d) => <option key={d.id} value={d.id}>{d.titre} ({d.date})</option>)}
          </select>
        </label>
        {doc && <a href={`/documents/${doc.id}/`}>Fiche</a>}
        {doc && <a href={`/comparer/?a=${doc.id}&va=${n}`}>Comparer</a>}
      </div>

      {bande && (
        <ol className="bande" ref={bandeRef} aria-label="Toutes les vues">
          {vues.map((v, i) => (
            <li key={i}><button type="button" aria-current={i + 1 === n ? 'true' : undefined} onClick={() => aller(i + 1)} aria-label={`Vue ${i + 1}, ${v.nom}`}>
              <img src={vignette(v)} alt="" loading="lazy" /><span className="outil">{i + 1}</span>
            </button></li>
          ))}
        </ol>
      )}

      <Visionneuse vue={vues[n - 1]} etiquette={`${ouvert.v?.titre ?? ''}, vue ${n}`} source={doc?.source} contraste={contraste} clarte={clarte} refViewer={viewer} />

      <div className="outils outil" role="toolbar" aria-label="Commandes du lecteur">
        <button type="button" className="bouton" disabled={n <= 1} onClick={() => aller(n - 1)}>Précédente</button>
        <label className="numero"><span className="sr">Numéro de vue</span><input key={n} className="champ" type="number" min={1} max={vues.length} defaultValue={n} onKeyDown={(e) => e.key === 'Enter' && aller(Number(e.currentTarget.value))} onBlur={(e) => Number(e.currentTarget.value) !== n && aller(Number(e.currentTarget.value) || n)} /> sur {vues.length || '…'}</label>
        <button type="button" className="bouton" disabled={n >= vues.length} onClick={() => aller(n + 1)}>Suivante</button>
        <span className="trait" />
        <button type="button" className="bouton" onClick={() => viewer.current?.viewport?.zoomBy(1.6)}>Agrandir</button>
        <button type="button" className="bouton" onClick={() => viewer.current?.viewport?.zoomBy(1 / 1.6)}>Réduire</button>
        <button type="button" className="bouton" onClick={() => viewer.current?.viewport?.goHome()}>Page entière</button>
        <button type="button" className="bouton" onClick={() => { const p = viewer.current?.viewport; p?.setRotation(p.getRotation() + 90); }}>Pivoter</button>
        <span className="trait" />
        <button type="button" className="bouton" aria-pressed={bande} onClick={() => setBande(!bande)}>Vignettes</button>
      </div>

      <aside className="volet" aria-label="Accompagnement de la lecture">
        <div className="onglets outil" role="tablist">
          {([['reperes', 'Repères'], ['texte', `Texte${passages.length ? ` (${passages.length})` : ''}`], ['notice', 'Notice']] as const).map(([k, t]) => (
            <button key={k} id={`o-${k}`} role="tab" type="button" aria-selected={volet === k} aria-controls="volet" onClick={() => setVolet(k)}>{t}</button>
          ))}
        </div>
        <div id="volet" role="tabpanel" aria-labelledby={`o-${volet}`} className="page" tabIndex={0}>
          {volet === 'reperes' && (doc?.reperes.length ? (
            <ul className="reperes">{doc.reperes.map((r) => <li key={r.vue}><button type="button" aria-current={r.vue === n - 1 ? 'true' : undefined} onClick={() => aller(r.vue + 1)}>{r.vignette && <img src={r.vignette} alt="" loading="lazy" />}<span>{r.legende}<small className="outil">vue {r.vue + 1}</small></span></button></li>)}</ul>
          ) : <p>Aucune planche n’a été repérée dans ce document. Parcourez les vignettes.</p>)}
          {volet === 'texte' && (ici.length ? (
            <>
              {ici.some((p) => p.traduction) && <div className="regards outil" role="group" aria-label="Affichage du texte">{([['deux', 'Les deux'], ['original', 'Original'], ['traduction', 'Traduction']] as const).map(([k, t]) => <button key={k} type="button" className="bouton" aria-pressed={regard === k} onClick={() => setRegard(k)}>{t}</button>)}</div>}
              {ici.map((p) => (
                <article key={p.id}>
                  <h2>{p.titre}</h2>
                  {(regard !== 'traduction' || !p.traduction) && <div lang={p.code}>{p.original.map((t, i) => <p key={i}>{t}</p>)}</div>}
                  {p.traduction && regard !== 'original' && <div className="trad">{p.traduction.map((t, i) => <p key={i}>{t}</p>)}</div>}
                  <p className="outil note">{p.note}</p>
                </article>
              ))}
            </>
          ) : (
            <>
              <p>Cette vue n’est pas transcrite.</p>
              {passages.length > 0 && <><p>Passages établis dans ce document :</p><ul className="renvois">{passages.map((p) => <li key={p.id}><button type="button" onClick={() => aller(p.vue + 1)}>{p.titre}, vue {p.vue + 1}</button></li>)}</ul></>}
              {doc?.texte && <p className="outil">Internet Archive propose un <a href={doc.texte} target="_blank" rel="noopener">texte brut du volume</a>, obtenu par reconnaissance automatique et non corrigé.</p>}
            </>
          ))}
          {volet === 'notice' && (
            <>
              {doc ? <dl className="outil"><dt>Auteur</dt><dd>{doc.auteur}</dd><dt>Date</dt><dd>{doc.date}</dd><dt>Conservation</dt><dd>{doc.institution}, {doc.cote}</dd><dt>Droits</dt><dd>{doc.droits}</dd><dt>Accès</dt><dd>{doc.source && <a href={doc.source} target="_blank" rel="noopener">Notice d’origine</a>}{doc.pdf && <><br /><a href={doc.pdf} target="_blank" rel="noopener">PDF officiel</a></>}<br /><a href={`/documents/${doc.id}/`}>Fiche complète</a></dd></dl> : <p>Document externe, ouvert depuis son manifeste IIIF. L’Index Noir n’en a pas vérifié le contenu ni les droits.</p>}
              <fieldset className="outil"><legend>Aide à la lecture</legend>
                <label>Contraste <input type="range" min={60} max={220} value={contraste} onChange={(e) => setContraste(+e.target.value)} /></label>
                <label>Clarté <input type="range" min={50} max={180} value={clarte} onChange={(e) => setClarte(+e.target.value)} /></label>
                <button type="button" className="bouton" onClick={() => { setContraste(100); setClarte(100); }}>Image d’origine</button>
              </fieldset>
              {doc && <form className="outil" onSubmit={(e) => { e.preventDefault(); if (!note.trim()) return; enregistrerNote({ texte: note.trim(), ref: `documents/${doc.id}`, titre: `${doc.titre}, vue ${n}`, href: `/lecteur/?doc=${doc.id}&vue=${n}` }).then(() => { setNote(''); setDit('Note enregistrée dans le carnet.'); }, () => setDit('Le navigateur refuse le stockage local.')); }}>
                <label>Note sur la vue {n}<textarea className="champ" rows={3} value={note} onChange={(e) => { setNote(e.target.value); setDit(''); }} /></label>
                <button className="bouton bouton-plein" type="submit">Enregistrer la note</button><p role="status">{dit}</p>
              </form>}
              <p className="outil">Clavier : Page suivante et Page précédente changent de vue. Dans l’image, les flèches déplacent, + et − zooment.</p>
            </>
          )}
        </div>
      </aside>
    </div>
  );
}

function Choisir({ docs, enCours, ouvrir, externe }: { docs: Awaited<ReturnType<typeof chargerDocs>>; enCours: boolean; ouvrir: (id: string) => void; externe: (m: string) => void }) {
  const [q, setQ] = useState('');
  const [m, setM] = useState('');
  const nu = (s: string) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  const l = docs.filter((d) => nu(`${d.titre} ${d.auteur} ${d.date} ${d.institution}`).includes(nu(q)));
  return (
    <div className="cadre choisir">
      <header><h1>Lecteur de manuscrits</h1><p>Choisissez un volume. Les images viennent, à pleine résolution, des serveurs de l’établissement qui conserve l’original.</p></header>
      <div className="double">
        <section>
          <label className="outil">Titre, auteur ou date<input className="champ" type="search" value={q} onChange={(e) => setQ(e.target.value)} /></label>
          {enCours ? <p role="status">Chargement du catalogue…</p> : l.length ? (
            <ul>{l.map((d) => <li key={d.id}><a className="doigt" href={`/lecteur/?doc=${d.id}`} onClick={(e) => { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); ouvrir(d.id); }}><span>{d.titre}</span><small className="outil">{d.date}, {d.institution}{d.passages > 0 && `, ${d.passages > 1 ? `${d.passages} passages transcrits` : '1 passage transcrit'}`}</small></a></li>)}</ul>
          ) : <p>Aucun titre ne correspond à « {q} ».</p>}
        </section>
        <form className="outil" onSubmit={(e) => { e.preventDefault(); externe(m.trim()); }}>
          <h2>Un document d’ailleurs</h2>
          <p>Collez l’adresse d’un manifeste IIIF : Gallica, Bodleian, e-codices et beaucoup d’autres en publient un pour chaque volume.</p>
          <label>Adresse du manifeste<input className="champ" type="url" required pattern="https://.*" placeholder="https://…/manifest.json" value={m} onChange={(e) => setM(e.target.value)} /></label>
          <button className="bouton">Ouvrir le manifeste</button>
        </form>
      </div>
    </div>
  );
}
