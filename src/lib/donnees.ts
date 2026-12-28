import { getCollection, getEntry, type CollectionEntry } from 'astro:content';
import provenance from '@/data/provenance.json';

export type Document = CollectionEntry<'documents'>;
export interface Provenance { manifeste: string; etiquette: string; vues: number; licence: string; page?: string; pdf?: string; verifie_le: string }
export const prov = (id?: string) => (id ? (provenance as unknown as Record<string, Provenance>)[id] : undefined);

export const siecle = (annee: number) => {
  if (annee < 0) return 'Antiquité';
  const s = Math.floor((annee - 1) / 100) + 1;
  if (s <= 8) return 'Antiquité';
  const r = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX'][s];
  return `${r}e siècle`;
};

/** « documents/x », « personnages/x », « entites/x » vers un libellé et une adresse. Une cible absente arrête le build. */
export async function cible(ref: string) {
  const [type, id] = ref.split('/') as ['documents' | 'personnages' | 'entites', string];
  const e = await getEntry(type, id);
  if (!e) throw new Error(`Relation vers une fiche inexistante : ${ref}`);
  const d = e.data as { titre?: string; nom?: string };
  return { type, id, href: `/${type}/${id}/`, nom: (d.titre ?? d.nom)! };
}

export interface Lien { de: string; vers: string; nature: string }
/** Toutes les relations déclarées dans les fiches, plus « auteur de » et les catalogues d'entités. */
export async function liens(): Promise<Lien[]> {
  const [docs, pers, ent, sources] = await Promise.all([getCollection('documents'), getCollection('personnages'), getCollection('entites'), getCollection('sources')]);
  const document = new Map(sources.flatMap((s) => (s.data.document ? [[s.id, s.data.document.id] as const] : [])));
  const l: Lien[] = [];
  for (const d of docs) {
    for (const a of d.data.auteurs) l.push({ de: `personnages/${a.id}`, vers: `documents/${d.id}`, nature: a.id === 'salomon' || a.id === 'hermes' || a.id === 'cyprien' ? 'auteur prétendu de' : 'auteur ou éditeur de' });
    for (const r of d.data.relations) l.push({ de: `documents/${d.id}`, vers: r.vers, nature: r.nature });
  }
  for (const p of pers) for (const r of p.data.relations) l.push({ de: `personnages/${p.id}`, vers: r.vers, nature: r.nature });
  for (const e of ent) {
    for (const d of new Set(e.data.attestations.flatMap((a) => document.get(a.source.id) ?? []))) l.push({ de: `documents/${d}`, vers: `entites/${e.id}`, nature: 'décrit' });
    for (const r of e.data.relations) l.push({ de: `entites/${e.id}`, vers: `entites/${r.vers}`, nature: r.nature });
  }
  return l;
}

/** Relations d'une fiche, dans les deux sens. */
export async function voisins(ref: string) {
  const tous = await liens();
  const sortants = tous.filter((l) => l.de === ref);
  const entrants = tous.filter((l) => l.vers === ref);
  const faire = async (r: string, nature: string, sens: 'sort' | 'entre') => ({ ...(await cible(r)), nature, sens });
  return [
    ...(await Promise.all(sortants.map((l) => faire(l.vers, l.nature, 'sort')))),
    ...(await Promise.all(entrants.map((l) => faire(l.de, l.nature, 'entre')))),
  ];
}

export const parDate = (a: Document, b: Document) => a.data.annee - b.data.annee;
export const alphabetique = (a: string, b: string) => a.localeCompare(b, 'fr', { sensitivity: 'base' });
export const pluriel = (n: number, mot: string, mots = `${mot}s`) => `${n} ${n > 1 ? mots : mot}`;
/** Vue IIIF : l'index machine commence à 0, le lecteur affiche à partir de 1. */
export const lienLecteur = (doc: string, vue = 0) => `/lecteur/?doc=${doc}&vue=${vue + 1}`;
