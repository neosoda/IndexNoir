# Consigne pour Antigravity : une illustration par entité

Tu travailles dans le dépôt IndexNoir, sur la branche `claude/gracious-goldberg-lhsmdp`. Tu disposes d'un outil de génération d'images : utilise-le, sans clé d'API ni script appelant un service externe. Si l'outil manque ou si le quota est épuisé, arrête-toi et dis-le. Ne remplace jamais une planche manquante par une image provisoire.

Lis d'abord `docs/superpowers/specs/2026-12-29-illustrations-contemporaines-design.md`, `DESIGN.md`, `docs/editorial.md` et `src/lib/iconographie.ts`.

## But

`src/content/entites.json` contient 926 entités. 68 ont déjà une figure ancienne. Crée une illustration contemporaine propre à chacune des 858 autres, et signale-la comme telle.

La liste à traiter : les entités dont `gravure` est faux et qui n'ont aucune pièce de type `representation` dans `src/data/entites-iconographie.json`. Vérifie que tu en trouves 858 avant de commencer.

## Trois étapes, avec un arrêt obligatoire

1. **Essai.** Produis seulement ces 12 planches : `lycas`, `isparetta`, `forneus`, `trodds`, `dorach-y-rhibyn`, `tibalang`, `cacus`, `melek-al-mout`, `bahaman`, `lamashtu`, `nefthada`, `theurgia-almesiel`. Montre-les ensemble sur une planche contact, avec leur consigne. **Arrête-toi et attends l'accord explicite de l'utilisateur.**
2. **Site.** Intègre les 12 planches validées (voir plus bas), puis lance les contrôles.
3. **Série.** Traite le reste par lots de 20. Après chaque lot : regarde chaque image, refais les ratées, mets le registre à jour, valide dans git. Le travail doit pouvoir reprendre après une coupure : une entité présente au registre avec son image n'est pas refaite.

## Écrire la consigne d'une image

Lis toutes les attestations de l'entité (`apparence`, `texte`, `resume`), puis `aspects`, `attributs`, `nature`, `categorie` et `traditions`. Écris ensuite un sujet de deux ou trois phrases en anglais.

- Garde chaque détail physique donné par la source : nombre d'yeux, vêtement, monture, animal, objet tenu.
- N'invente pas un détail en le présentant comme venu de la source.
- Les textes marqués `lecture: "ocr"` contiennent des erreurs, et parfois la notice voisine. Ignore ce qui ne parle pas de l'entité.
- Si la source ne décrit pas l'entité, compose à partir de sa nature, de son rang et de sa tradition, et marque `decrite: false`.
- Varie posture, cadrage, silhouette et attribut. Deux ducs de la Theurgia Goetia ne doivent pas se confondre. Avant chaque lot, relis les sujets déjà écrits pour une même nature.
- Une notice collective (peuple, troupe) montre un groupe.

Ajoute toujours ce style, sans le modifier d'une planche à l'autre :

> Original black ink engraving in the manner of nineteenth-century wood engraving, fine parallel hatching and cross-hatching, strong readable silhouette, single subject centered with generous margins, isolated on a plain pure white background, black ink only, no grey wash, no color, no frame, no border, no lettering, no signature, no watermark, no seal, no sigil. Portrait format 4:5.

## Limites

- Aucun texte, sceau ou signe magique dans l'image : un faux sceau passerait pour un document.
- Ne copie ni une gravure de 1863 ni une œuvre existante. Pour `lamashtu` et les autres figures à iconographie antique connue, n'imite pas une pièce archéologique.
- Divinités de religions vivantes : figure digne, conforme à leur tradition. Ne reprends pas les moqueries du *Dictionnaire infernal*.
- Tradition islamique : jamais de prophète. Pour un ange, privilégie une figure ailée voilée ou de dos.
- Peuples hors d'Europe : pas de caricature.
- Pas de nudité, pas de scène sexuelle, pas de violence complaisante. Un enfant n'est jamais montré blessé.

## Fichiers

- `public/img/c/<id>.webp` (760 × 840 au plus) et `public/img/c/<id>-s.webp` (480 × 600 au plus). Le préfixe `c/` est réservé aux créations : n'écris jamais dans `e/`, `s/`, `x/`, `d/`, `o/` ni `p/`.
- Fond blanc rendu transparent : reprends la méthode de la fonction `detourer` de `tools/collecte/illustrations.py`, sans importer ce fichier. Vise 70 Ko au plus pour les deux tailles réunies.
- `src/data/images.json` : une clé `c/<id>` avec `l`, `h`, `ls`, `hs` et `credit`. Pas de `doc` ni de `vue` : l'image ne vient d'aucun ouvrage. Ne touche pas aux clés existantes.
- `src/data/entites-creations.json`, le registre : `{ "<id>": { "decrite": true, "sujet": "…", "consigne": "…", "outil": "…", "date": "AAAA-MM-JJ", "alt": "…" } }`. `consigne` est le texte exact envoyé, `outil` le nom affiché par ton générateur, `alt` une description en français de ce que l'on voit réellement.

## Intégration au site

- `src/lib/iconographie.ts` : ajoute la nature `creation`, libellée « Illustration contemporaine ». Lis le registre et l'image `c/<id>`.
- Ordre sur la fiche : gravure de 1863 ou représentation historique, puis création, puis sceaux, mentions et contexte. Une création prend la tête de fiche seulement s'il n'y a pas de figure ancienne. Les sceaux restent visibles dessous.
- `src/components/IllustrationEntite.astro` : la création renvoie vers `/methode/`, pas vers une source. Son attribut `alt` vient du registre.
- Légende : « Illustration contemporaine générée par IA, sans valeur documentaire. » Si `decrite` est faux, ajoute : « La source ne décrit pas cette entité : la figure est imaginée. »
- `estGravure` dans `src/lib/images.ts` doit aussi reconnaître `c/`, car c'est de l'encre sur fond transparent.
- `src/pages/entites/index.astro` : ajoute « Illustration contemporaine » au filtre Illustration.
- Crée `src/pages/entites/creations.astro`, galerie séparée de `galerie.astro`, avec un avertissement en tête. Images en chargement différé. Lie-la depuis l'encyclopédie.
- `tools/verification/contenu.mjs` : chaque entrée du registre a une entité connue, une image, une `consigne` et un `alt`, et aucune entité ayant une figure ancienne n'a de création. À la fin de la série seulement, exige que les 926 entités soient couvertes.
- Page Méthode, `docs/editorial.md` et README : aucune image ancienne n'est générée ni retouchée ; les illustrations contemporaines sont générées par IA et signalées. Remplace la phrase « aucune gravure n’est inventée » du guide. Mets à jour les chiffres.

Textes du site en français, phrases courtes, sans tiret cadratin.

## Contrôles

```bash
npm ci
npm run check
npm run build
npm run verifier
```

Ouvre ensuite au moins `/entites/lycas/`, `/entites/forneus/` (création puis sceau), `/entites/bael/` (inchangée), `/entites/henoch-michael/` (inchangée) et la nouvelle galerie, sur ordinateur et sur téléphone.

Refuse et refais toute image qui contient du texte, un cadre, un fond gris, une anatomie ratée, ou qui contredit la source. Rapporte les échecs tels quels. Ne pousse que sur cette branche et n'ouvre pas de demande de fusion sans accord.
