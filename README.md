# L'Index Noir

Bibliothèque numérique francophone sur l'histoire de la magie, de la sorcellerie, de la démonologie et des sciences occultes.

On entre par un grimoire en trois dimensions, posé sur une table. Ses pages mènent à treize salles et à de vrais documents, lus dans leur fac-similé et décrits avec leur cote, leurs droits et leur degré de certitude.

![Le grimoire fermé](docs/captures/accueil-clos-ordinateur.jpg)

![La table des salles](docs/captures/accueil-table-ordinateur.jpg)

## Contenu

- 174 documents, 82 personnages, 926 fiches d’entités, 42 sceaux et symboles, 82 entrées de glossaire
- 5 dossiers d'enquête, 91 dates, 74 lieux, et les 3 219 accusés du Survey of Scottish Witchcraft
- lecteur IIIF avec transcription et traduction en regard, comparateur, atlas, graphe des relations, recherche intégrale
- carnet de recherche conservé dans le navigateur, export BibTeX et RIS

## Lancer

Node 22 ou suivant.

```
npm install
npm run build
npm run preview
```

Le site répond sur http://localhost:4321. `npm run dev` suffit pour écrire, mais la recherche demande un build.

Avec Docker :

```
docker compose up --build
```

## Documentation

- [Technique](docs/technique.md) : architecture, scène, vérifications, déploiement sur Coolify
- [Éditoriale](docs/editorial.md) : vérification des sources, statuts, limites connues
- [Inventaire des pistes](docs/inventaire/README.md) : notices à examiner, accès bloqués
- [Inventaire des entités](docs/inventaire/entites.md) : sources dépouillées, chiffres, ce qui reste
- [Direction artistique](DESIGN.md)

## Honnêteté

Les documents sont conservés par les établissements cités. Leurs images ne sont ni générées ni redessinées. Le grimoire de l'accueil est une reconstitution. Les textes et le code ont été rédigés avec une IA et n'ont pas été relus par un comité scientifique.

Les images gardent les droits indiqués sur chaque fiche. Caractères IM Fell, EB Garamond et Ysabeau sous licence OFL. Fond de carte Natural Earth, domaine public.

![Les diables de Loudun](docs/captures/dossier-ordinateur.jpg)

![Le lecteur](docs/captures/lecteur-ordinateur.jpg)
