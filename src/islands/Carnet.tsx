import { useEffect, useRef, useState } from 'react';
import * as K from '@/scripts/carnet';
import { bibtex, ris, texte } from '@/lib/citations';
import { telecharger } from '@/scripts/telecharger';
import { chargerDocs } from './donnees';

const quand = (t: number) => new Date(t).toLocaleString('fr-FR', { dateStyle: 'long', timeStyle: 'short' });

export default function Carnet() {
  const [e, setE] = useState<{ f: K.Favori[]; n: K.Note[]; h: K.Visite[] } | null>(null);
  const [panne, setPanne] = useState(false);
  const [dit, setDit] = useState('');
  const [libre, setLibre] = useState('');
  const [edite, setEdite] = useState<string | null>(null);
  const [q, setQ] = useState('');
  const fichier = useRef<HTMLInputElement>(null);
  const relire = () => Promise.all([K.favoris(), K.notes(), K.historique()]).then(([f, n, h]) => setE({ f, n, h }), () => setPanne(true));
  useEffect(() => { relire(); }, []);
  const biblio = async (format: 'bib' | 'ris' | 'txt') => {
    const ids = new Set(e!.f.filter((x) => x.ref.startsWith('documents/')).map((x) => x.ref.slice(10)));
    try {
      const r = (await chargerDocs()).filter((d) => ids.has(d.id)).map((d) => d.reference);
      telecharger(`index-noir.${format}`, r.map(format === 'bib' ? bibtex : format === 'ris' ? ris : texte).join(format === 'ris' ? '\n' : '\n\n'));
      setDit(`Bibliographie exportée : ${r.length} ${r.length > 1 ? 'documents' : 'document'}.`);
    } catch { setDit('Le catalogue n’a pas pu être chargé. Réessayez.'); }
  };
  if (panne) return <p className="avis">Ce navigateur refuse le stockage local, sans doute à cause de la navigation privée. Le carnet est indisponible ici.</p>;
  if (!e) return <p role="status">Ouverture du carnet…</p>;
  const nu = (s: string) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  const notes = e.n.filter((n) => nu(`${n.texte} ${n.titre ?? ''}`).includes(nu(q)));
  const docs = e.f.filter((x) => x.ref.startsWith('documents/')).length;
  return (
    <div className="carnet-page">
      <section>
        <h2>Notes</h2>
        <form onSubmit={(x) => { x.preventDefault(); if (libre.trim()) K.enregistrerNote({ texte: libre.trim() }).then(() => { setLibre(''); setDit('Note enregistrée.'); relire(); }); }}>
          <label className="outil" htmlFor="libre">Nouvelle note</label><textarea id="libre" className="champ" rows={3} value={libre} onChange={(x) => setLibre(x.target.value)} />
          <button className="bouton bouton-plein">Enregistrer la note</button>
        </form>
        {e.n.length > 3 && <label className="outil filtre">Chercher dans mes notes<input className="champ" type="search" value={q} onChange={(x) => setQ(x.target.value)} /></label>}
        {notes.length ? <ul className="notes">{notes.map((n) => (
          <li key={n.id}>
            {edite === n.id ? (
              <form onSubmit={(x) => { x.preventDefault(); const t = String(new FormData(x.currentTarget).get('t')).trim(); if (t) K.enregistrerNote({ ...n, texte: t }).then(() => { setEdite(null); relire(); }); }}><textarea name="t" aria-label="Texte de la note" className="champ" rows={4} defaultValue={n.texte} autoFocus /><p className="gestes"><button className="bouton bouton-plein">Enregistrer</button><button type="button" className="bouton" onClick={() => setEdite(null)}>Annuler</button></p></form>
            ) : <p className="mot">{n.texte}</p>}
            <p className="outil">{n.href && <><a href={n.href}>{n.titre}</a>, </>}{quand(n.modifie)}</p>
            {edite !== n.id && <p className="gestes outil"><button type="button" onClick={() => setEdite(n.id)}>Corriger</button><button type="button" onClick={() => K.supprimerNote(n.id).then(() => { setDit('Note supprimée.'); relire(); })}>Supprimer</button></p>}
          </li>))}</ul> : <p className="rien">{e.n.length ? 'Aucune note ne contient ces mots.' : 'Aucune note. Vous pouvez en prendre ici, au bas de chaque fiche ou dans le lecteur, vue par vue.'}</p>}
      </section>
      <section>
        <h2>Favoris</h2>
        {e.f.length ? <ul className="favs">{e.f.map((f) => <li key={f.ref}>{f.image ? <img src={f.image} alt="" loading="lazy" /> : <span />}<div><a href={f.href}>{f.titre}</a><p className="outil">{f.detail}</p><p className="gestes outil"><button type="button" onClick={() => K.retirerFavori(f.ref).then(relire)}>Retirer</button></p></div></li>)}</ul> : <p className="rien">Aucun favori. Au bas d’une fiche, choisissez « Garder dans mon carnet ».</p>}
        <h3>Bibliographie de mes documents</h3>
        <p className="outil">{docs ? `${docs} ${docs > 1 ? 'documents gardés' : 'document gardé'}, prêts pour Zotero, LaTeX ou un traitement de texte.` : 'Gardez au moins un document pour exporter une bibliographie.'}</p>
        <p className="gestes"><button type="button" className="bouton" disabled={!docs} onClick={() => biblio('bib')}>BibTeX</button><button type="button" className="bouton" disabled={!docs} onClick={() => biblio('ris')}>RIS</button><button type="button" className="bouton" disabled={!docs} onClick={() => biblio('txt')}>Texte</button></p>
        <h2 className="second">Derniers passages</h2>
        {e.h.length ? <><ul className="hist">{e.h.slice(0, 15).map((h) => <li key={h.ref}><a href={h.href}>{h.titre}</a><span className="outil">{quand(h.quand)}</span></li>)}</ul><button type="button" className="bouton" onClick={() => K.effacerHistorique().then(relire)}>Effacer l’historique</button></> : <p className="rien">Aucune fiche consultée sur cet appareil.</p>}
      </section>
      <section className="garde">
        <h2>Emporter le carnet</h2>
        <p>Le carnet vit dans ce navigateur et nulle part ailleurs. Il disparaît si vous effacez les données du site : exportez-le pour le conserver ou le déplacer.</p>
        <p className="gestes"><button type="button" className="bouton" onClick={async () => { telecharger('carnet-index-noir.json', JSON.stringify(await K.exporter(), null, 1), 'application/json'); setDit('Carnet exporté.'); }}>Exporter le carnet</button><button type="button" className="bouton" onClick={() => fichier.current!.click()}>Importer un carnet</button></p>
        <input ref={fichier} type="file" accept="application/json,.json" hidden aria-label="Fichier de carnet" onChange={async (x) => { const f = x.target.files?.[0]; if (!f) return; try { const n = await K.importer(JSON.parse(await f.text())); setDit(`${n} ${n > 1 ? 'éléments importés' : 'élément importé'}.`); relire(); } catch (err) { setDit(err instanceof SyntaxError ? 'Ce fichier n’est pas un JSON lisible.' : (err as Error).message); } x.target.value = ''; }} />
        <p role="status" className="outil dit">{dit}</p>
      </section>
    </div>
  );
}
