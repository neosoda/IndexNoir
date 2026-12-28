import { defineMiddleware } from 'astro:middleware';
import { fr } from '@/lib/typo';
/** Applique la typographie française au texte rendu, au moment du build. Le balisage, les scripts et les attributs ne sont pas touchés. */
export const onRequest = defineMiddleware(async (_, suivant) => {
  const r = await suivant();
  const type = r.headers.get('content-type') ?? '';
  if (type.includes('application/json')) return new Response(fr(await r.text()), r);
  if (!type.includes('text/html')) return r;
  const html = await r.text();
  return new Response(html.replace(/(<(script|style|textarea)\b[\s\S]*?<\/\2>|<[^>]*>)|([^<]+)/g, (_m, balise, _n, texte) => balise ?? fr(texte)), r);
});
