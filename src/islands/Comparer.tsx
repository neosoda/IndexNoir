import type OpenSeadragon from 'openseadragon';
import { useCallback, useRef, useState, type RefObject } from 'react';
import { Visionneuse } from './Visionneuse';
import { adresse, chargerDocs, chargerVues, useCharge, type Doc } from './donnees';

/** Rapprochements choisis à la main, dont les pages ont été vérifiées sur les fac-similés. */
const paires = [
  { a: ['de-praestigiis-daemonum', 465], b: ['dictionnaire-infernal', 85], t: 'Baël, le texte et l’image', d: 'Trois têtes dans le latin de 1583, une araignée en 1863.' },
  { a: ['clavicules-rabbi-salomon', 33], b: ['key-of-solomon-mathers', 8], t: 'Figures de Salomon, à la plume et gravées', d: 'Une clavicule française et l’édition anglaise de 1889.' },
  { a: ['de-occulta-philosophia', 166], b: ['the-magus', 175], t: 'Le carré du Soleil', d: 'Ce que Barrett reprend à Agrippa, deux siècles et demi plus tard.' },
  { a: ['steganographia', 12], b: ['cryptomenytices', 9], t: 'La Stéganographie et son décodeur', d: 'Le livre de Trithème, puis l’ouvrage qui en donne la clé.' },
  { a: ['monde-primitif', 711], b: ['tarot-des-bohemiens', 9], t: 'Le tarot de 1781 à 1889', d: 'Les atouts de Court de Gébelin et ceux d’Oswald Wirth, publiés par Papus.' },
] as const;

type Cote = 'a' | 'b';
export default function Comparer() {
  const docs = useCharge(chargerDocs, []);
  const [etat, setEtat] = useState(() => { const q = new URLSearchParams(location.search); const v = (k: string) => Math.max(1, Number(q.get(k)) || 1); return { a: q.get('a') ?? '', va: v('va'), b: q.get('b') ?? '', vb: v('vb') }; });
  const [lie, setLie] = useState(true);
  const va = useRef<OpenSeadragon.Viewer | null>(null), vb = useRef<OpenSeadragon.Viewer | null>(null);
  const meneur = useRef<Cote | null>(null);
  const maj = (x: Partial<typeof etat>) => { const n = { ...etat, ...x }; setEtat(n); adresse({ a: n.a || undefined, va: n.a ? String(n.va) : undefined, b: n.b || undefined, vb: n.b ? String(n.vb) : undefined }); };
  // Le côté manipulé entraîne l'autre, proportionnellement à sa page entière.
  const suivre = useCallback((c: Cote, v: OpenSeadragon.Viewer) => {
    if (!lie || meneur.current !== c) return;
    const o = (c === 'a' ? vb : va).current;
    if (!o?.isOpen() || !v.isOpen()) return;
    const rel = v.viewport.getZoom(true) / v.viewport.getHomeZoom(), r = v.world.getItemAt(0)?.getBounds(), s = o.world.getItemAt(0)?.getBounds();
    if (!r || !s) return;
    const p = v.viewport.getCenter(true);
    o.viewport.zoomTo(o.viewport.getHomeZoom() * rel, undefined, true);
    p.x = s.x + ((p.x - r.x) / r.width) * s.width;
    p.y = s.y + ((p.y - r.y) / r.height) * s.height;
    o.viewport.panTo(p, true);
  }, [lie]);
  const deux = (f: (v: OpenSeadragon.Viewer) => void) => { meneur.current = null; [va.current, vb.current].forEach((v) => v?.isOpen() && f(v)); };

  return (
    <div className="comparer">
      <header className="cadre"><h1>Comparer</h1><p>Deux documents côte à côte. Le mouvement de l’un entraîne l’autre, pour suivre une figure d’une copie à la suivante.</p></header>
      {docs.err && <p className="cadre avis">Le catalogue n’a pas pu être chargé. Rechargez la page.</p>}
      <div className="cadre outils outil">
        <button type="button" className="bouton" aria-pressed={lie} onClick={() => setLie(!lie)}>Mouvements liés</button>
        <button type="button" className="bouton" onClick={() => deux((v) => v.viewport.zoomBy(1.6))}>Agrandir</button>
        <button type="button" className="bouton" onClick={() => deux((v) => v.viewport.zoomBy(1 / 1.6))}>Réduire</button>
        <button type="button" className="bouton" onClick={() => deux((v) => v.viewport.goHome())}>Pages entières</button>
        <button type="button" className="bouton" disabled={!etat.a && !etat.b} onClick={() => maj({ a: etat.b, va: etat.vb, b: etat.a, vb: etat.va })}>Échanger</button>
      </div>
      <div className="paire">
        {(['a', 'b'] as const).map((c) => (
          <div key={c} onPointerDownCapture={() => (meneur.current = c)} onWheelCapture={() => (meneur.current = c)} onKeyDownCapture={() => (meneur.current = c)} style={{ minWidth: 0 }}>
            <Pan docs={docs.v ?? []} nom={c === 'a' ? 'Premier document' : 'Second document'} id={etat[c]} vue={c === 'a' ? etat.va : etat.vb} ref_={c === 'a' ? va : vb} surBouge={(v) => suivre(c, v)} change={(id, vue) => maj(c === 'a' ? { a: id, va: vue } : { b: id, vb: vue })} />
          </div>
        ))}
      </div>
      <section className="cadre rapprochements"><h2>Rapprochements proposés</h2><ul>{paires.map((p) => <li key={p.t}><button type="button" onClick={() => { maj({ a: p.a[0], va: p.a[1], b: p.b[0], vb: p.b[1] }); document.querySelector('.paire')?.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }}><strong>{p.t}</strong>{p.d}</button></li>)}</ul></section>
    </div>
  );
}

function Pan({ docs, nom, id, vue, change, ref_, surBouge }: { docs: Doc[]; nom: string; id: string; vue: number; change: (id: string, v: number) => void; ref_: RefObject<OpenSeadragon.Viewer | null>; surBouge: (v: OpenSeadragon.Viewer) => void }) {
  const d = docs.find((x) => x.id === id);
  const vues = useCharge(async () => (d ? chargerVues(d) : []), [d?.id]);
  const max = vues.v?.length ?? 0, n = Math.min(vue, Math.max(1, max));
  return (
    <section className="pan" aria-label={nom}>
      <div className="haut outil"><label><span className="sr">{nom}</span><select className="champ" value={id} onChange={(e) => change(e.target.value, 1)}><option value="">{nom}…</option>{docs.map((x) => <option key={x.id} value={x.id}>{x.titre} ({x.date})</option>)}</select></label></div>
      {d ? <Visionneuse vue={vues.v?.[n - 1]} etiquette={`${d.titre}, vue ${n}`} source={d.source} refViewer={ref_} surBouge={surBouge} /> : <p className="vide">Choisissez un document dans la liste, ou l’un des rapprochements proposés plus bas.</p>}
      <div className="bas outil">
        <button type="button" className="bouton" disabled={!d || n <= 1} onClick={() => change(id, n - 1)}>Précédente</button>
        <label className="numero"><span className="sr">Vue</span><input key={`${id}${n}`} className="champ" type="number" min={1} max={max || 1} defaultValue={n} disabled={!d} onKeyDown={(e) => e.key === 'Enter' && change(id, Math.min(max, Math.max(1, Number(e.currentTarget.value) || 1)))} /> sur {max || '…'}</label>
        <button type="button" className="bouton" disabled={!d || n >= max} onClick={() => change(id, n + 1)}>Suivante</button>
        {d && <a href={`/documents/${d.id}/`}>Fiche</a>}
      </div>
    </section>
  );
}
