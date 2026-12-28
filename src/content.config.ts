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

/** Sources des notices d'entités : une par ouvrage ou corpus. */
const sources = defineCollection({
  loader: file('./src/content/sources.json'),
  schema: z.object({
    titre: z.string(),
    court: z.string(),
    auteur: z.string(),
    date: z.string(),
    /** Année de l'état du texte, pour ordonner les attestations (négative avant notre ère). */
    annee: z.number(),
    langue: z.string(),
    url: z.url(),
    edition: z.string(),
    droits: z.string(),
    consulte: z.string(),
    document: reference('documents').optional(),
  }),
});

/** Ce qu'une source dit d'un nom. Rien n'est fusionné : chaque texte garde sa description, son rang et ses légions. */
const attestation = z.object({
  source: reference('sources'),
  nom: z.string().optional(),
  texte: z.string().optional(),
  langue: z.string().optional(),
  vue: z.number().optional(),
  /** image : relu sur le fac-similé ; ocr : reconnaissance automatique non relue ; transcription : d'après une transcription éditée. */
  lecture: z.enum(['image', 'ocr', 'transcription']).optional(),
  repere: z.string().optional(),
  numero: z.number().optional(),
  rang: z.string().optional(),
  legions: z.number().nullable().optional(),
  apparence: z.string().optional(),
  pouvoirs: z.string().optional(),
  resume: z.string().optional(),
  /** Autres références relevées pour ce même ouvrage : édition, emplacement, adresse. */
  renvois: z.array(z.object({ edition: z.string(), repere: z.string(), url: z.url().optional() })).default([]),
});

export const categories = ['demon', 'ange', 'ange-dechu', 'esprit', 'genie', 'divinite', 'fee', 'lutin', 'revenant', 'geant', 'creature', 'elementaire', 'collectif'] as const;

const entites = defineCollection({
  loader: file('./src/content/entites.json'),
  schema: z.object({
    nom: z.string(),
    variantes: z.array(z.string()).default([]),
    nature: z.string(),
    categorie: z.enum(categories),
    traditions: z.array(z.string()).default([]),
    attestations: z.array(attestation).min(1),
    relations: z.array(z.object({ vers: z.string(), nature: z.string(), statut })).default([]),
    gravure: z.boolean().default(false),
    aspects: z.array(z.string()).default([]),
    subordonnes: z.array(z.object({ source: reference('sources'), noms: z.array(z.string()) })).default([]),
    /** Commentaire historique relu, présent pour les fiches développées à la main. */
    commentaire: z.string().optional(),
    attributs: z.array(z.string()).default([]),
    periodes: z.array(z.string()).default([]),
    documentation: z.enum(['developpee', 'breve', 'mention']),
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

export const collections = { documents, personnages, entites, dossiers, glossaire, bibliographie, lieux, evenements, passages, resumes, symboles, sources };
