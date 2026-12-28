import { getCollection, type CollectionEntry } from 'astro:content';
import { alphabetique } from '@/lib/donnees';

export type Entite = CollectionEntry<'entites'>;
export type Attestation = Entite['data']['attestations'][number];
export type Source = CollectionEntry<'sources'>;

export const CATEGORIES: Record<Entite['data']['categorie'], string> = {
  demon: 'Démons', ange: 'Anges', 'ange-dechu': 'Anges déchus', esprit: 'Esprits', genie: 'Génies et djinns', divinite: 'Divinités', fee: 'Fées', lutin: 'Lutins', revenant: 'Revenants', geant: 'Géants', creature: 'Créatures', elementaire: 'Élémentaires', collectif: 'Peuples et troupes',
};
export const TRADITIONS: Record<string, string> = {
  'demonologie-chretienne': 'Démonologie chrétienne', biblique: 'Biblique', 'magie-medievale': 'Magie médiévale', 'occultisme-renaissance': 'Occultisme de la Renaissance', 'grimoires-francais': 'Grimoires français', juive: 'Juive', 'juive-apocryphe': 'Juive, textes apocryphes', mesopotamienne: 'Mésopotamienne', egyptienne: 'Égyptienne', 'arabe-islamique': 'Arabe et islamique', perse: 'Perse', indienne: 'Indienne', asiatique: 'Asie orientale', 'greco-romaine': 'Grecque et romaine', nordique: 'Nordique', germanique: 'Germanique', slave: 'Slave', celtique: 'Celtique', britannique: 'Britannique', 'folklore-francais': 'Folklore français', amerique: 'Amériques', afrique: 'Afrique', oceanie: 'Océanie', 'non-precisee': 'Non précisée',
};
export const DOCUMENTATION = { developpee: 'Développée', breve: 'Brève', mention: 'Simple mention' } as const;
export const LECTURE = {
  image: 'Citée d’après le fac-similé.',
  ocr: 'Texte reconnu par un logiciel, non relu : vérifier sur la page avant de le citer.',
  transcription: 'D’après une transcription éditée, non relue sur l’original.',
} as const;

export async function lesEntites() {
  return (await getCollection('entites')).sort((a, b) => alphabetique(a.data.nom, b.data.nom));
}
export async function lesSources() {
  return new Map((await getCollection('sources')).map((s) => [s.id, s]));
}
export const initiale = (nom: string) => nom.normalize('NFD').replace(/[^A-Za-z]/g, '').charAt(0).toUpperCase() || '#';
export const nu = (s: string) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
export const sourcesDe = (e: Entite) => [...new Set(e.data.attestations.map((a) => a.source.id))];
/** Tout ce par quoi on doit pouvoir trouver une fiche : nom, graphies, noms dans les sources, troupe. */
export const motsCles = (e: Entite) =>
  nu([...new Set([e.data.nom, ...e.data.variantes, ...e.data.attestations.flatMap((a) => a.nom ?? []), ...e.data.subordonnes.flatMap((s) => s.noms)])].join(' '));
