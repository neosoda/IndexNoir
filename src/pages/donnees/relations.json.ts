import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import { suite } from '@/lib/typo';
import { liens } from '@/lib/donnees';
export const GET: APIRoute = async () => {
  const [d, p, e, l] = await Promise.all([getCollection('documents'), getCollection('personnages'), getCollection('entites'), liens()]);
  // Le graphe ne porte que les fiches développées à la main : des centaines de points le rendraient illisible et lent.
  const tracees = e.filter((x) => x.data.commentaire);
  const gardees = new Set(tracees.map((x) => `entites/${x.id}`));
  const utiles = l.filter((x) => [x.de, x.vers].every((r) => !r.startsWith('entites/') || gardees.has(r)));
  const noeuds = [
    ...d.map((x) => ({ id: `documents/${x.id}`, nom: x.data.titre, type: 'document', detail: `${x.data.auteur}, ${suite(x.data.date)}`, resume: x.data.resume })),
    ...p.map((x) => ({ id: `personnages/${x.id}`, nom: x.data.nom, type: 'personnage', detail: `${x.data.role}, ${x.data.dates}`, resume: x.data.resume })),
    ...tracees.map((x) => ({ id: `entites/${x.id}`, nom: x.data.nom, type: 'entite', detail: x.data.nature, resume: x.data.commentaire! })),
  ];
  return new Response(JSON.stringify({ noeuds, liens: utiles }), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
};
