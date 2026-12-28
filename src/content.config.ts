import { defineCollection, reference } from 'astro:content';
import { glob, file } from 'astro/loaders';
import { z } from 'astro/zod';

const statut = z.enum(['fait', 'croyance', 'legende', 'interpretation', 'hypothese']);
const assertions = z.array(z.object({ statut, texte: z.string() })).default([]);
const relation = z.object({ vers: z.string(), nature: z.string() });

const documents = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/documents' }),
  schema: z.object({
    titre: z.string(),
    titre_original: z.string(),
    auteur: z.string(),
    auteurs: z.array(reference('personnages')).default([]),
    date: z.string(),
    annee: z.number(),
    date_pretendue: z.string().optional(),
    type: z.enum(['manuscrit', 'imprimé', 'objet', 'estampe', 'jeu']),
    collections: z.array(z.string()).min(1),
    langues: z.array(z.string()),
    institution: z.string(),
    cote: z.string(),
    publication: z.string().optional(),
    lieux: z.array(reference('lieux')).default([]),
    provenance: z.string(),
    support: z.string().optional(),
    resume: z.string(),
    /** Identifiant dans public/iiif ; absent si aucune numérisation n'est réutilisable. */
    iiif: z.string().optional(),
    /** Clés de src/data/images.json, la première sert d'image principale. */
    images: z.array(z.object({ cle: z.string(), legende: z.string() })).default([]),
    image_distante: z.object({ vue: z.number(), legende: z.string() }).optional(),
    source: z.string().optional(),
    droits: z.string(),
    assertions,
    biblio: z.array(reference('bibliographie')).default([]),
    relations: z.array(relation).default([]),
  }),
});

const personnages = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/personnages' }),
  schema: z.object({
    nom: z.string(),
    tri: z.string(),
    dates: z.string(),
    naissance: z.number().optional(),
    mort: z.number().optional(),
    role: z.string(),
    resume: z.string(),
    image: z.string().optional(),
    legende: z.string().optional(),
    lieux: z.array(reference('lieux')).default([]),
    assertions,
    biblio: z.array(reference('bibliographie')).default([]),
    relations: z.array(relation).default([]),
  }),
});

const entites = defineCollection({
  loader: file('./src/content/entites.json'),
  schema: z.object({
    nom: z.string(),
    variantes: z.array(z.string()).default([]),
    nature: z.string(),
    gravure: z.boolean().default(false),
    /** Rang et légions dans la Goetia éditée en 1904 (réimpression 1916). */
    goetia: z.object({ numero: z.number(), rang: z.string(), legions: z.number().nullable() }).optional(),
    weyer: z.boolean().optional(),
    /** Notice du Dictionnaire infernal de 1863, citée d'après le fac-similé. */
    notice: z.string().optional(),
    vue: z.number().int().nonnegative().optional(),
    commentaire: z.string(),
    aspects: z.array(z.string()).default([]),
    attributs: z.array(z.string()).default([]),
    categorie: z.string(),
    traditions: z.array(z.string()).min(1),
    periodes: z.array(z.string()).min(1),
    sources: z.array(z.object({
      doc: z.string(), repere: z.string(), edition: z.string(),
      url: z.string().url().optional(), vue: z.number().int().nonnegative().optional(),
      verification: z.enum(['fac-simile', 'transcription', 'hérité']), statut,
    })).min(1),
    relations: z.array(relation).default([]),
  }),
});

const dossiers = defineCollection({
  loader: glob({ pattern: '**/*.mdx', base: './src/content/dossiers' }),
  schema: z.object({
    titre: z.string(),
    question: z.string(),
    resume: z.string(),
    periode: z.string(),
    ordre: z.number(),
    image: z.string(),
    legende: z.string(),
    pieces: z.array(reference('documents')),
    personnes: z.array(reference('personnages')).default([]),
    biblio: z.array(reference('bibliographie')).default([]),
  }),
});

const glossaire = defineCollection({
  loader: file('./src/content/glossaire.json'),
  schema: z.object({ terme: z.string(), etymologie: z.string().optional(), definition: z.string(), voir: z.array(z.string()).default([]) }),
});

const bibliographie = defineCollection({
  loader: file('./src/content/bibliographie.json'),
  schema: z.object({
    type: z.enum(['livre', 'article', 'edition']),
    auteur: z.string(),
    titre: z.string(),
    dans: z.string().optional(),
    editeur: z.string().optional(),
    lieu: z.string().optional(),
    annee: z.string(),
    pages: z.string().optional(),
  }),
});

const lieux = defineCollection({
  loader: file('./src/content/lieux.json'),
  schema: z.object({ nom: z.string(), pays: z.string(), lat: z.number(), lon: z.number(), nature: z.array(z.enum(['impression', 'proces', 'savoir', 'conservation', 'objet'])), texte: z.string() }),
});

const evenements = defineCollection({
  loader: file('./src/content/evenements.json'),
  schema: z.object({ annee: z.number(), date: z.string(), titre: z.string(), texte: z.string(), theme: z.enum(['livres', 'proces', 'savoirs', 'societes']), lien: z.string().optional() }),
});

const passages = defineCollection({
  loader: file('./src/content/passages.json'),
  schema: z.object({
    doc: z.string(),
    vue: z.number(),
    titre: z.string(),
    langue: z.string(),
    code: z.string(),
    original: z.array(z.string()),
    traduction: z.array(z.string()).optional(),
    note: z.string(),
  }),
});

/** Résumé du contenu des documents dont aucun passage n'est transcrit. La clé est l'identifiant du document. */
const resumes = defineCollection({
  loader: file('./src/content/resumes.json'),
  schema: z.object({
    /** Ce sur quoi le résumé s'appuie : pages du volume, notice, ou connaissance générale de l'œuvre. */
    appui: z.enum(['ouvrage', 'notice', 'oeuvre']),
    note: z.string().optional(),
    texte: z.array(z.string()).min(1),
    parties: z.array(z.object({ vue: z.number(), titre: z.string(), texte: z.string().optional() })).default([]),
  }),
});

const symboles = defineCollection({
  loader: file('./src/content/symboles.json'),
  schema: z.object({ nom: z.string(), famille: z.enum(['Pentacles et sceaux', 'Cercles', 'Alphabets et chiffres', 'Figures philosophiques']), doc: z.string(), vue: z.number(), image: z.string(), texte: z.string() }),
});

export const collections = { documents, personnages, entites, dossiers, glossaire, bibliographie, lieux, evenements, passages, resumes, symboles };
