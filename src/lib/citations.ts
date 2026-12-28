import type { Document } from './donnees';
export interface Reference { type: string; auteur: string; titre: string; annee: string; dans?: string; editeur?: string; lieu?: string; pages?: string; url?: string; cote?: string; institution?: string }

const cle = (r: Reference) => `${r.auteur.split(/[ ,]/)[0].normalize('NFD').replace(/[^A-Za-z]/g, '')}${r.annee.match(/\d{3,4}/)?.[0] ?? ''}`.toLowerCase();
const champ = (n: string, v?: string) => (v ? `  ${n} = {${v}},\n` : '');

export function bibtex(r: Reference) {
  const t = r.type === 'article' ? 'article' : r.type === 'manuscrit' || r.type === 'objet' || r.type === 'estampe' || r.type === 'jeu' ? 'misc' : 'book';
  return `@${t}{${cle(r)},\n${champ('author', r.auteur.replace(/ ; /g, ' and '))}${champ('title', r.titre)}${champ(t === 'article' ? 'journal' : 'publisher', t === 'article' ? r.dans : r.editeur)}${champ('address', r.lieu)}${champ('year', r.annee)}${champ('pages', r.pages?.replace('-', '--'))}${champ('howpublished', [r.institution, r.cote].filter(Boolean).join(', ') || undefined)}${champ('url', r.url)}}`;
}
export function ris(r: Reference) {
  const t = r.type === 'article' ? 'JOUR' : r.type === 'manuscrit' ? 'MANSCPT' : ['objet', 'estampe', 'jeu'].includes(r.type) ? 'ART' : 'BOOK';
  const l = [`TY  - ${t}`, ...r.auteur.split(' ; ').map((a) => `AU  - ${a}`), `TI  - ${r.titre}`];
  if (r.dans) l.push(`JO  - ${r.dans}`);
  if (r.editeur) l.push(`PB  - ${r.editeur}`);
  if (r.lieu) l.push(`CY  - ${r.lieu}`);
  l.push(`PY  - ${r.annee.match(/\d{3,4}/)?.[0] ?? r.annee}`);
  if (r.pages) l.push(`SP  - ${r.pages.split('-')[0]}`, `EP  - ${r.pages.split('-')[1] ?? ''}`);
  if (r.institution) l.push(`DP  - ${r.institution}`);
  if (r.cote) l.push(`CN  - ${r.cote}`);
  if (r.url) l.push(`UR  - ${r.url}`);
  return [...l, 'ER  - '].join('\n');
}
export function texte(r: Reference) {
  return `${[r.auteur, r.titre, r.dans, r.lieu && r.editeur ? `${r.lieu}, ${r.editeur}` : r.editeur, r.institution, r.cote, r.annee, r.pages && `p. ${r.pages}`].filter(Boolean).join(', ')}.${r.url ? ` ${r.url}` : ''}`;
}
export function referenceDocument(d: Document, base: URL | undefined): Reference {
  const x = d.data;
  return { type: x.type, auteur: x.auteur, titre: x.titre_original, annee: x.date, editeur: x.publication, institution: x.institution, cote: x.cote, url: x.source ?? new URL(`/documents/${d.id}/`, base).href };
}
