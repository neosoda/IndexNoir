import { useEffect, useState } from 'react';
import type { Reference } from '@/lib/citations';
export interface Repere { vue: number; legende: string; vignette?: string }
export interface Planche { url: string; petite: string; legende: string; l: number; h: number }
export interface Doc { id: string; titre: string; auteur: string; date: string; institution: string; cote: string; droits: string; source?: string; pdf?: string; texte?: string; iiif?: string; reperes: Repere[]; planches?: Planche[]; passages: number; reference: Reference }
export interface Vue { nom: string; service?: string; image?: string; petite?: string }
export interface Passage { id: string; vue: number; titre: string; langue: string; code: string; original: string[]; traduction?: string[]; note: string }

const lire = async <T,>(u: string): Promise<T> => {
  const r = await fetch(u);
  if (!r.ok) throw new Error(`${r.status}`);
  return r.json() as Promise<T>;
};

let cache: Promise<Doc[]> | undefined;
export const chargerDocs = () => (cache ??= lire<Doc[]>('/donnees/documents.json').catch((e) => { cache = undefined; throw e; }));

export async function chargerVues(d: Doc): Promise<Vue[]> {
  if (!d.iiif) return (d.planches ?? []).map((p) => ({ nom: p.legende, image: p.url, petite: p.petite }));
  const m = await lire<{ vues: { l: string; s: string }[] }>(`/iiif/${d.iiif}.json`);
  return m.vues.map((v) => ({ nom: v.l, service: v.s }));
}
export const chargerPassages = (d: Doc) => (d.passages ? lire<Passage[]>(`/donnees/passages/${d.id}.json`) : Promise.resolve([]));

const texteIIIF = (x: unknown): string => {
  if (!x) return '';
  if (typeof x === 'string') return x;
  if (Array.isArray(x)) return x.map(texteIIIF).join(' ');
  const o = x as Record<string, unknown>;
  return texteIIIF(o['@value'] ?? o.fr ?? o.none ?? Object.values(o)[0]);
};
/** Lit un manifeste IIIF externe, versions 2 et 3 de l'API Presentation. */
export async function chargerManifeste(adresse: string): Promise<{ titre: string; vues: Vue[] }> {
  const u = new URL(adresse);
  if (u.protocol !== 'https:') throw new Error('L’adresse du manifeste doit commencer par https://');
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const m = await lire<any>(u.href);
  const https = (s?: string) => (s && /^https?:\/\//.test(s) ? s.replace(/^http:/, 'https:').replace(/\/(info\.json)?$/, '') : undefined);
  const premier = <T,>(x: T | T[] | undefined) => (Array.isArray(x) ? x[0] : x);
  const vues: Vue[] = m.items
    ? m.items.map((c: any, i: number) => { const b = premier<any>(c.items?.[0]?.items?.[0]?.body); const s = premier<any>(b?.service); return { nom: texteIIIF(c.label) || String(i + 1), service: https(s?.id ?? s?.['@id']), image: https(b?.id) }; })
    : (m.sequences?.[0]?.canvases ?? []).map((c: any, i: number) => { const r = c.images?.[0]?.resource; const s = premier<any>(r?.service); return { nom: texteIIIF(c.label) || String(i + 1), service: https(s?.['@id'] ?? s?.id), image: https(r?.['@id']) }; });
  if (!vues.length) throw new Error('Ce manifeste ne contient aucune image lisible.');
  return { titre: texteIIIF(m.label) || 'Document externe', vues };
}
export const vignette = (v: Vue, l = 120) => v.petite ?? (v.service ? `${v.service}/full/${l},/0/default.jpg` : v.image);

/** Chargement asynchrone annulable, avec les trois états. */
export function useCharge<T>(f: () => Promise<T>, dep: unknown[]) {
  const [e, set] = useState<{ v?: T; err?: Error; enCours: boolean }>({ enCours: true });
  useEffect(() => {
    let vivant = true;
    set({ enCours: true });
    f().then((v) => vivant && set({ v, enCours: false }), (err: Error) => vivant && set({ err, enCours: false }));
    return () => { vivant = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, dep);
  return e;
}
export const adresse = (maj: Record<string, string | undefined>) => {
  const q = new URLSearchParams(location.search);
  for (const [k, v] of Object.entries(maj)) v ? q.set(k, v) : q.delete(k);
  history.replaceState(null, '', `${location.pathname}${q.size ? `?${q}` : ''}`);
};
