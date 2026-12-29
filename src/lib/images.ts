import brut from '@/data/images.json';
import generees from '@/data/entites-illustrations-generees.json';
export interface Image { l: number; h: number; ls: number; hs: number; doc?: string; vue?: number; source?: string; credit?: string; mot?: number[] }
const images: Record<string, Image> = { ...brut, ...generees };

export function image(cle: string) {
  const i = images[cle];
  if (!i) throw new Error(`Image inconnue : ${cle}. Lancez tools/collecte/illustrations.py ou corrigez la clé.`);
  return { ...i, cle, grande: `/img/${cle}.webp`, petite: `/img/${cle}-s.webp` };
}
export const imageExiste = (cle: string) => cle in images;
/** Une gravure détourée est de l'encre sur fond transparent : elle se pose sur du papier, jamais sur du noir. */
export const estGravure = (cle: string) => cle.startsWith('e/') || cle.startsWith('s/');
