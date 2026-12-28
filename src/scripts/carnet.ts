/** Carnet personnel. Tout reste dans l'IndexedDB du navigateur : aucune donnée n'est envoyée. */
import { openDB, type DBSchema, type IDBPDatabase } from 'idb';

export interface Favori { ref: string; titre: string; href: string; detail: string; image?: string; ajoute: number }
export interface Note { id: string; texte: string; ref?: string; titre?: string; href?: string; cree: number; modifie: number }
export interface Visite { ref: string; titre: string; href: string; quand: number }
interface Schema extends DBSchema {
  favoris: { key: string; value: Favori };
  notes: { key: string; value: Note };
  historique: { key: string; value: Visite };
}

let base: Promise<IDBPDatabase<Schema>> | undefined;
const db = () => (base ??= openDB<Schema>('index-noir', 1, {
  upgrade(d) {
    d.createObjectStore('favoris', { keyPath: 'ref' });
    d.createObjectStore('notes', { keyPath: 'id' });
    d.createObjectStore('historique', { keyPath: 'ref' });
  },
}));

export const favoris = async () => (await (await db()).getAll('favoris')).sort((a, b) => b.ajoute - a.ajoute);
export const estFavori = async (ref: string) => Boolean(await (await db()).get('favoris', ref));
export async function basculerFavori(f: Omit<Favori, 'ajoute'>) {
  const d = await db();
  if (await d.get('favoris', f.ref)) { await d.delete('favoris', f.ref); return false; }
  await d.put('favoris', { ...f, ajoute: Date.now() });
  return true;
}
export const retirerFavori = async (ref: string) => (await db()).delete('favoris', ref);

export const notes = async () => (await (await db()).getAll('notes')).sort((a, b) => b.modifie - a.modifie);
export async function enregistrerNote(n: Partial<Note> & { texte: string }) {
  const t = Date.now();
  const note: Note = { ...n, id: n.id ?? crypto.randomUUID?.() ?? `${t}-${Math.random().toString(36).slice(2)}`, texte: n.texte, cree: n.cree ?? t, modifie: t };
  await (await db()).put('notes', note);
  return note;
}
export const supprimerNote = async (id: string) => (await db()).delete('notes', id);

export const historique = async () => (await (await db()).getAll('historique')).sort((a, b) => b.quand - a.quand);
export async function noterVisite(v: Omit<Visite, 'quand'>) {
  const d = await db();
  await d.put('historique', { ...v, quand: Date.now() });
  const tout = await historique();
  for (const vieux of tout.slice(100)) await d.delete('historique', vieux.ref);
}
export const effacerHistorique = async () => (await db()).clear('historique');

export async function exporter() {
  return { format: 'index-noir/1', exporte: new Date().toISOString(), favoris: await favoris(), notes: await notes(), historique: await historique() };
}
export async function importer(brut: unknown) {
  const x = brut as { format?: string; favoris?: Favori[]; notes?: Note[]; historique?: Visite[] };
  if (x?.format !== 'index-noir/1') throw new Error('Ce fichier n’est pas un carnet exporté par L’Index Noir.');
  // Les adresses importées doivent rester internes au site.
  const interne = (h?: string) => !h || /^\/(?!\/)/.test(h);
  const d = await db();
  let n = 0;
  for (const f of x.favoris ?? []) if (typeof f?.ref === 'string' && interne(f.href) && interne(f.image)) { await d.put('favoris', f); n++; }
  for (const f of x.notes ?? []) if (typeof f?.id === 'string' && typeof f.texte === 'string' && interne(f.href)) { await d.put('notes', f); n++; }
  for (const f of x.historique ?? []) if (typeof f?.ref === 'string' && interne(f.href)) { await d.put('historique', f); n++; }
  return n;
}
