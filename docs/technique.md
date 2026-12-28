# Documentation technique

Site statique, sans serveur applicatif ni base de données.

| Besoin | Choix |
| --- | --- |
| Pages | Astro, TypeScript, collections de contenu validées par Zod |
| Interfaces | React, chargé seulement sur l'accueil, le lecteur, le comparateur et le carnet |
| Scène | Three.js, React Three Fiber, GSAP |
| Lecteur | OpenSeadragon, manifestes IIIF Presentation 2 et 3 |
| Atlas, graphe | Leaflet sur un fond Natural Earth local, Cytoscape |
| Recherche | Pagefind, index créé au build |
| Carnet | IndexedDB, dans le navigateur du lecteur |

## Arborescence

```
src/content/      documents, personnages, dossiers (Markdown) ; entités, lieux, glossaire, passages, résumés (JSON)
src/data/         collections, statuts, dimensions des images, provenance relevée dans les manifestes
src/islands/      composants React
src/scripts/scene/  géométrie des feuillets et composition des pages du grimoire
public/iiif/      manifestes allégés
public/img/       images du domaine public (d documents, e entités, o objets, p portraits)
public/scene/     modèle GLB en deux qualités, papier, fond, rendu fixe
tools/            collecte, Blender, identité, vérification
```

## Ajouter un document

1. Ajouter la source dans `tools/collecte/sources.json`, puis `python tools/collecte/manifestes.py <id>`. Lancer ensuite `python tools/collecte/liens.py <id>`, qui relève la page de l'établissement et le PDF.
2. Voir les vues d'un coup d'œil : `python tools/collecte/planche_contact.py <id> planche.jpg`.
3. Choisir les images dans `tools/collecte/illustrations.json`, puis `python tools/collecte/illustrations.py <id>` (ou `manquantes`). La rubrique `met_details` y découpe un détail dans une vue complémentaire du Met.
Une pièce Wellcome d'une seule image s'ajoute avec `{"img": ["L0039753"], "titre": ..., "licence": ..., "page": ...}`.

Pour chercher des candidats : `python tools/collecte/moisson.py` (voir [l'inventaire](inventaire/README.md)). Pour garder les originaux en local : `python tools/collecte/telecharger.py`, qui écrit dans `corpus/`, hors Git.

4. Écrire `src/content/documents/<id>.md`. Le schéma est dans `src/content.config.ts`.
5. `npm run build`, puis `npm run verifier`.

Pour la Wellcome, prendre l'adresse `page` écrite par `liens.py` dans `provenance.json`. Les manifestes gardent d'anciens identifiants de notice, et neuf fiches renvoyaient ainsi vers une page 404. `npm run verifier` compare désormais les deux adresses.

Attention aux numéros : `vue` compte à partir de 0 dans les données, à partir de 1 dans l'adresse et dans les textes.

## Corpus et inventaire

Les originaux vivent dans `corpus/`, ignoré par Git. Seuls leurs inventaires (URL, taille, SHA-256) sont versionnés, dans `docs/recherche/inventaire/`.

```
python tools/collecte/acquerir.py              # lots de acquisitions.json
python tools/collecte/acquerir.py --fonds      # documents déjà au catalogue : manifeste, OCR, PDF
python tools/collecte/acquerir.py --verifier   # recalcule les empreintes, sans réseau
python tools/collecte/traiter.py [--ocr]       # texte, langue, noms repérés ; --ocr demande Tesseract
python tools/collecte/ecosse.py                # données de la page /ecosse/
python tools/collecte/manifestes_locaux.py     # manifestes Newberry et Library of Congress
python tools/collecte/inventaire.py            # tableau de bord docs/recherche/inventaire/README.md
```

Dépendances : Python 3.11, `pillow`, `pymupdf`, et pour `--ocr` `tesseract` avec les langues `eng`, `lat`, `fra`. Compter environ 6 Go.

## Les entités

`src/content/entites.json` et `sources.json` sont **engendrés** : ne pas les modifier à la main.

```
python3 tools/collecte/entites/recuperer.py   textes publics dans corpus/textes (environ 140 Mo)
python3 tools/collecte/entites/dico.py        découpe le Dictionnaire infernal en notices
python3 tools/collecte/entites/weyer.py       découpe la Pseudomonarchia
python3 tools/collecte/entites/construire.py  écrit les deux fichiers
```

| Fichier | Rôle |
| --- | --- |
| `base.json` | les 239 fiches publiées avant cette campagne, reprises avec leurs identifiants |
| `goetia_fr.tsv`, `theurgia.tsv` | catalogues transposés en français |
| `autres.tsv` | noms des autres ouvrages, avec le repère et le mot contrôlé dans le texte |
| `gravures.tsv` | associations nom et gravure vérifiées sur la page |
| `dico_selection.py` | tri des notices qui désignent un être |

`gravures.py` propose des associations à partir des cadres repérés par la reconnaissance de caractères. Après examen, les reporter dans `gravures.tsv` et dans `illustrations.json`, puis lancer `illustrations.py manquantes`.

## La scène

`tools/blender/grimoire.py` construit la reliure, les fermoirs, la table et les objets avec le module `bpy`, sans interface. Le livre s'ouvre par une cinématique : chaque feuillet suit un arc centré sur la charnière, puis une droite, à longueur constante. La formule est la même dans Blender et dans `src/scripts/scene/feuillets.ts`, ce qui permet d'animer l'ouverture en direct.

Posée, une feuille en vol épouse exactement la page de repos : elle se pose sans saut et sans la traverser. Pendant l'ouverture, les deux piles montrent du papier vierge, et le dernier feuillet porte la page de titre. La scène rend ses premières images derrière le noir, le temps de préparer ombrages et textures. Un geste fait pendant un tour de page l'accélère, puis s'exécute.

Les pages sont composées dans un canevas par `pages.ts`, à partir des vraies fiches. Leurs zones cliquables sont doublées par une liste accessible au clavier.

Reconstruire le modèle (Python 3.11 ou suivant, module `bpy`, Pillow, NumPy) :

```
python tools/blender/sources.py
python tools/blender/textures.py
python tools/blender/grimoire.py glb
node tools/blender/compresser.mjs
```

Adaptation : modèle léger et moins de poussières sur petit écran, résolution réduite si la cadence baisse, rendu arrêté hors de l'écran, image fixe sans WebGL 2, en mouvement réduit ou en économie de données.

## Vérifier

```
npm run check      types
npm run verifier   liens, ancres, vues, données et images du site construit
npm run feuillets  géométrie du livre : aucune feuille ne traverse une page posée
npm run parcours   actionne chaque commande dans Chrome, aux quatre largeurs
npm run captures   refait docs/captures
```

`parcours` et `captures` demandent Google Chrome et un site servi (`npm run preview`). `SITE=http://…` change l'adresse testée. `npm run parcours -- atlas` ne lance que les essais dont le nom contient « atlas ».

## Déployer

```
docker compose up --build
```

Sur Coolify : ressource de type Dockerfile, port 8080, contrôle de santé sur `/sante`. Déclarer `SITE_URL` comme **variable de build**, avec l'adresse publique complète : elle entre dans les URL canoniques, le plan du site et `robots.txt`. Aucun secret, aucun volume.

En ligne : <https://indexnoir.techsentinel.fr>, application `indexnoir` du projet `MonGithub`, réseau `proxy`. Chaque push sur `main` redéploie le site. Deux particularités de ce serveur :

- Le proxy nomme ses entrées `web` et `websecure`. Coolify écrit `http` et `https` par défaut : le site répond alors 404 alors que son conteneur est sain. Les étiquettes de l'application ont été corrigées et ne sont plus régénérées. Si le domaine change, les corriger à la main.
- Cloudflare garde quelques minutes en cache les 404 des fichiers `.js` et complète `robots.txt` pour écarter les robots d'IA.

L'image tourne sans privilèges et supporte un système de fichiers en lecture seule. La politique de sécurité n'admet aucun script extérieur. Les images restent ouvertes à `https:`, car elles viennent des établissements.

## Dépendances extérieures

Le lecteur dépend des serveurs IIIF. Internet Archive répond parfois par une erreur 502 : le lecteur propose alors de redemander l'image. Les fiches et leurs planches principales restent lisibles sans ces serveurs.

## Versions imposées

`overrides`, dans `package.json`, remplace des versions vulnérables que deux outils de fabrication réclament encore : `css-select`, `css-what` et `domutils` pour svgo 4.1.0 (tiré par Astro), `glob` pour caporal 0.0.10 (tiré par `@gltf-transform/cli`). Quand ces outils auront suivi, retirer l'entrée correspondante, puis lancer `npm install` et `npm audit`. Ne pas lancer `npm audit fix --force` : la commande ferait reculer Astro en version 5.

`pagefind` est figé en 1.5.2. Le programme de la version 1.6.0 exige un processeur avec AVX2, que le serveur Coolify n'a pas (Pentium Gold G6500T) : la construction s'y arrête sans message. Avant toute montée de version, l'essayer sur ce serveur.
