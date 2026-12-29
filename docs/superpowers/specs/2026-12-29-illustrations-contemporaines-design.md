# Une illustration propre à chaque entité

But : que chacune des 926 fiches montre une image qui n'appartient qu'à elle.

## Constat

| Fiches | Nombre |
| --- | --- |
| Avec une figure ancienne (61 gravures de 1863, 7 œuvres sur Commons) | 68 |
| Avec un sceau, une mention du nom ou une page de contexte, sans figure | 151 |
| Sans image | 707 |

277 fiches sont de simples mentions : la source ne décrit pas l'être nommé. Aucun fonds ancien connu ici ne couvre donc les 858 fiches sans figure.

## Approches

1. **Illustrations contemporaines générées, signalées comme telles (retenu).** Couvre tout. Change une règle du guide éditorial.
2. Découpe du nom dans le fac-similé. Authentique, mais c'est du texte, et environ 200 fiches resteraient vides.
3. Dessins vectoriels composés par programme. Sans clé ni coût, mais les mêmes éléments reviendraient d'une fiche à l'autre.

## Règles

- Une planche par entité sans figure. Style commun : gravure à l'encre, trait et hachures, fond de parchemin, aucun texte dans l'image.
- Le sujet suit la description des sources. À défaut, il suit la nature, le rang et la tradition, et la légende dit que la source ne décrit pas l'entité.
- Légende : « Illustration contemporaine générée par IA, sans valeur documentaire. »
- Aucune pièce ancienne n'est modifiée. Une gravure reste en tête de fiche ; un sceau reste visible sous la planche.
- Divinités de religions vivantes : traitement sobre, sans reprendre les caricatures du *Dictionnaire infernal*.
- Entités islamiques : aucune représentation de prophète ; anges et djinns seulement.
- Chaque planche est regardée avant publication.

## Site

- Nouvelle nature `creation` à côté de `representation`, `sceau`, `mention` et `contexte`, avec son filtre.
- Galerie séparée de celle de 1863.
- Page Méthode, guide éditorial et README mis à jour : la règle « aucune gravure n'est inventée » devient « aucune image ancienne n'est générée ni retouchée ; les créations sont signalées ».
- Un registre versionné garde pour chaque planche le modèle, la date et la consigne envoyée.
- Poids : les images actuelles d'entités pèsent environ 130 Ko par fiche, soit près de 115 Mo pour 858 fiches. La taille et la compression sont fixées pendant l'essai.

## Production

Serveur MCP `@jimothy-snicket/gemini-image-mcp`, version figée 0.7.1, code relu le 29/12/2026 : il n'appelle que l'API de Google. Modèle proposé : `gemini-nano-banana-3`, environ 0,04 $ par image selon la table du serveur, soit environ 35 $ pour 858 images sans les reprises. Tarif à confirmer sur la facture de l'essai. Plafond horaire de dépense activé.

## Essai : 12 planches

| Fiche | Ce qu'elle éprouve |
| --- | --- |
| lycas | description précise : corps très noir, peau de loup |
| isparetta | divinité d'une religion vivante : trois yeux, huit mains |
| forneus | esprit de la Goetia, monstre marin, sceau conservé |
| trodds | lutins vêtus de gris, chapeau rouge |
| dorach-y-rhibyn | fée aux ailes de cuir contre une vitre |
| tibalang | fantôme géant, hors d'Europe |
| cacus | ogre mi-homme mi-bouc |
| melek-al-mout | ange de la mort, tradition perse |
| bahaman | génie bienveillant, gardien du bétail |
| lamashtu | iconographie ancienne connue, à ne pas contrefaire |
| nefthada | simple mention, aucune description |
| un duc de la Theurgia Goetia | série de 79 noms semblables : prouver qu'ils restent distincts |

La série complète ne part qu'après validation de ces 12 planches.
