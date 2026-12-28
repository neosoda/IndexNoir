import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
export async function getStaticPaths() {
  const p = await getCollection('passages');
  return [...new Set(p.map((x) => x.data.doc))].map((doc) => ({ params: { doc }, props: { l: p.filter((x) => x.data.doc === doc).map((x) => ({ id: x.id, ...x.data })) } }));
}
export const GET: APIRoute = ({ props }) => new Response(JSON.stringify(props.l), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
