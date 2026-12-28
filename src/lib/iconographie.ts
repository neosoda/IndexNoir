import { createHash } from 'node:crypto';
import type { CollectionEntry } from 'astro:content';
import brut from '@/data/entites-iconographie.json';
import { image } from '@/lib/images';
import { lienLecteur } from '@/lib/donnees';

type Nature = 'representation' | 'sceau' | 'contexte';
type Piece = { type: Nature; legende: string; credit: string; droits: string; cle?: string; fichier?: string; doc?: string; vue?: number };
export type Illustration = Piece & { grande: string; petite: string; href: string; distante: boolean; largeur?: number; hauteur?: number };
const donnees = brut as Record<string, Piece[]>;
export const typeIllustration = (t: Nature) => ({ representation: 'Représentation historique', sceau: 'Sceau historique', contexte: 'Document de contexte' })[t];

// Les noms de fichiers sont des titres relevés dans le catalogue Commons, non des URL devinées.
// Wikimedia calcule son chemin public à partir du MD5 du nom canonique.
export function urlCommons(fichier: string) {
  const nom = fichier.replaceAll(' ', '_');
  const hash = createHash('md5').update(nom).digest('hex');
  return `https://upload.wikimedia.org/wikipedia/commons/${hash[0]}/${hash.slice(0, 2)}/${encodeURIComponent(nom)}`;
}
export function illustrationsEntite(e: CollectionEntry<'entites'>): Illustration[] {
  const r: Illustration[] = [];
  if (e.data.gravure) {
    const i = image(`e/${e.id}`);
    r.push({ type: 'representation', legende: `${e.data.nom}, gravure du Dictionnaire infernal (1863).`, credit: 'Louis Le Breton ; Collin de Plancy', droits: 'Droits précisés sur la fiche du document', grande: i.grande, petite: i.petite, href: lienLecteur('dictionnaire-infernal', i.vue), distante: false, largeur: i.l, hauteur: i.h });
  }
  for (const p of donnees[e.id] ?? []) {
    // La gravure de 1863 détourée dans le dépôt remplace sa copie distante.
    if (e.data.gravure && p.fichier && p.type === 'representation' && p.credit.includes('Le Breton')) continue;
    if (p.cle && p.doc && p.vue !== undefined) {
      const i = image(p.cle);
      r.push({ ...p, grande: i.grande, petite: i.petite, href: lienLecteur(p.doc, p.vue), distante: false, largeur: i.l, hauteur: i.h });
    } else if (p.fichier) {
      const url = urlCommons(p.fichier);
      r.push({ ...p, grande: url, petite: url, href: 'https://commons.wikimedia.org/wiki/File:' + encodeURIComponent(p.fichier.replaceAll(' ', '_')), distante: true });
    }
  }
  return r;
}
