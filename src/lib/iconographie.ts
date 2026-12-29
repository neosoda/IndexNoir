import { createHash } from 'node:crypto';
import type { Entite } from '@/lib/entites';
import brut from '@/data/entites-iconographie.json';
import { image, imageExiste } from '@/lib/images';
import { lienLecteur } from '@/lib/donnees';

type Nature = 'representation' | 'sceau' | 'mention' | 'contexte';
type Piece = { type: Nature; legende: string; credit: string; droits: string; cle?: string; fichier?: string; doc?: string; vue?: number };
export type Illustration = Piece & { grande: string; petite: string; href: string; distante: boolean; largeur?: number; hauteur?: number; largeurPetite?: number; hauteurPetite?: number; mot?: number[] };
const DECOUPES: Record<string, { type: Nature; credit: string; legende: (nom: string, vue: number) => string }> = {
  'goetia-1916': { type: 'sceau', credit: 'Goetia, réimpression de 1916', legende: (n, v) => `Sceau de ${n}, planche de la Goetia, vue ${v}.` },
  'arbatel-1575': { type: 'sceau', credit: 'Arbatel, 1575', legende: (n, v) => `Caractère de ${n} dans l’Arbatel, vue ${v}.` },
  'livre-henoch-martin': { type: 'mention', credit: 'François Martin, 1906', legende: (n, v) => `Le nom de ${n} dans le Livre d’Hénoch, vue ${v}. Ce passage n’est pas un portrait.` },
};
const donnees = brut as Record<string, Piece[]>;
export const typeIllustration = (t: Nature) => ({ representation: 'Représentation historique', sceau: 'Sceau ou caractère', mention: 'Mention du nom', contexte: 'Document de contexte' })[t];

export function illustrationGeneree(e: Entite) {
  const cle = `g/${e.id}`;
  return imageExiste(cle) ? image(cle) : undefined;
}

// Les noms de fichiers sont des titres relevés dans le catalogue Commons, non des URL devinées.
// Wikimedia calcule son chemin public à partir du MD5 du nom canonique.
export function urlCommons(fichier: string) {
  const nom = fichier.replaceAll(' ', '_');
  const hash = createHash('md5').update(nom).digest('hex');
  return `https://upload.wikimedia.org/wikipedia/commons/${hash[0]}/${hash.slice(0, 2)}/${encodeURIComponent(nom)}`;
}
export function illustrationsEntite(e: Entite): Illustration[] {
  // La gravure de 1863 est affichée par les pages elles-mêmes : on n'ajoute ici que le reste.
  const r: Illustration[] = [];
  // Découpes locales (tools/collecte/illustrations.py) : la nature se déduit de l'ouvrage d'origine.
  for (const cle of [`e/${e.id}`, `s/${e.id}`, `s/${e.id}-2`, `x/${e.id}`]) {
    // e/ sert aussi aux gravures du Dictionnaire infernal, déjà ajoutées : leur ouvrage n'est pas dans DECOUPES.
    if (!imageExiste(cle)) continue;
    const i = image(cle);
    const source = DECOUPES[i.doc!];
    if (!source) continue;
    r.push({ type: source.type, legende: cle.endsWith('-2') ? source.legende(e.data.nom, i.vue! + 1).replace(/^Sceau/, 'Second sceau') : source.legende(e.data.nom, i.vue! + 1), credit: source.credit, droits: 'Droits précisés sur la fiche du document', grande: i.grande, petite: i.petite, href: lienLecteur(i.doc!, i.vue!), distante: false, largeur: i.l, hauteur: i.h, largeurPetite: i.ls, hauteurPetite: i.hs, mot: i.mot });
  }
  for (const p of donnees[e.id] ?? []) {
    if (p.cle && p.doc && p.vue !== undefined) {
      const i = image(p.cle);
      r.push({ ...p, grande: i.grande, petite: i.petite, href: lienLecteur(p.doc, p.vue), distante: false, largeur: i.l, hauteur: i.h, largeurPetite: i.ls, hauteurPetite: i.hs });
    } else if (p.fichier) {
      const url = urlCommons(p.fichier);
      r.push({ ...p, grande: url, petite: url, href: 'https://commons.wikimedia.org/wiki/File:' + encodeURIComponent(p.fichier.replaceAll(' ', '_')), distante: true });
    }
  }
  return r;
}
