import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import { image } from '@/lib/images';
import { prov, parDate } from '@/lib/donnees';
import { referenceDocument } from '@/lib/citations';
/** Index léger des documents pour les îlots : lecteur, comparaison, carnet. */
export const GET: APIRoute = async ({ site }) => {
  const passages = await getCollection('passages');
  const docs = (await getCollection('documents')).sort(parDate).map((d) => {
    const p = prov(d.data.iiif);
    const reperes = d.data.images.map((i) => ({ ...i, im: image(i.cle) }));
    const ia = p?.page?.match(/archive\.org\/details\/([\w.-]+)/)?.[1];
    return {
      id: d.id, titre: d.data.titre, auteur: d.data.auteur, date: d.data.date, institution: d.data.institution, cote: d.data.cote,
      droits: d.data.droits, source: d.data.source, pdf: p?.pdf, texte: ia && `https://archive.org/stream/${ia}/${ia}_djvu.txt`,
      iiif: d.data.iiif,
      reperes: [
        ...(d.data.image_distante ? [d.data.image_distante] : []),
        ...reperes.filter((r) => r.im.vue !== undefined).map((r) => ({ vue: r.im.vue!, legende: r.legende, vignette: r.im.petite })),
      ].sort((a, b) => a.vue - b.vue),
      planches: d.data.iiif ? undefined : reperes.map((r) => ({ url: r.im.grande, petite: r.im.petite, legende: r.legende, l: r.im.l, h: r.im.h })),
      passages: passages.filter((q) => q.data.doc === d.id).length,
      reference: referenceDocument(d, site),
    };
  });
  return new Response(JSON.stringify(docs), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
};
