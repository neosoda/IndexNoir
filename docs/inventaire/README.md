# Inventaire des pistes

Les noms et les ouvrages de l'encyclopédie ont leur [inventaire propre](entites.md).

État au 28/12/2026.

`pistes.jsonl` contient 665 notices relevées automatiquement dans le catalogue de la Wellcome Collection (384) et dans l'Internet Archive (281). **Une piste n'est pas une source vérifiée** : aucune n'a été ouverte vue par vue, et la recherche par mots ramène du bruit. Rien n'en entre dans l'Index sans la procédure de [docs/editorial.md](../editorial.md).

| Thème | Notices |
| --- | --- |
| Sociétés, magnétisme | 98 |
| Procès | 88 |
| Alchimie | 87 |
| Magie savante | 84 |
| Judaïsme, gnose | 82 |
| Démonologie | 53 |
| Traditions populaires | 43 |
| Grand Est | 41 |
| Afrique, Amériques | 35 |
| Islam | 28 |
| Asie, Pacifique | 26 |

Relancer la moisson après avoir modifié `tools/collecte/requetes.json` :

```bash
python3 tools/collecte/moisson.py
```

## À traiter en priorité

Une autre campagne, fusionnée le même jour, a déjà intégré des ouvrages présents dans `pistes.jsonl` (voir [son compte rendu](../recherche/2026-12-28-campagne.md)). Comparer avec `src/data/provenance.json` avant d’ajouter.

| Piste | Pourquoi | Où |
| --- | --- | --- |
| Kircher, *Mundus subterraneus* | science et merveilles | Internet Archive |
| *Raziel* (1701) | kabbale pratique juive | à chercher, à vérifier vue par vue |
| Nider, *Formicarius*, édition de 1602 | source du XVe siècle sur les premières chasses | Internet Archive, `bub_gb_Wc9WEqgqjZQC` |
| Flamel, traduction anglaise de 1624 | comparaison avec l'édition de 1612 | à localiser |
| Autres manuscrits éthiopiens et arabes, séries de talismans chinois et de gouaches de Sri Lanka | la Wellcome en conserve d'autres | `pistes.jsonl` |
| Autres exemplaires d'Indagine | départager date et imprimeur | à localiser |
| Manuscrits de Munich, du Vatican, d'Oxford, e-codices | nécromancie médiévale | serveurs joignables, droits à lire pièce par pièce |
| Archives de Meurthe-et-Moselle (série B), des Vosges, du Bas-Rhin et du Haut-Rhin | pièces de procès du Grand Est | inventaires en ligne ou sur place |
| Dom Calmet, Rémy, Agrippa à Woippy | prolonger le dossier sur le vol | notices et articles à ouvrir |

## Accès bloqués pendant la campagne

| Fonds | Constat |
| --- | --- |
| Gallica | refus 403 |
| Library of Congress | pas de réponse |
| HathiTrust | refus 403 |
| British Library (API) | pas de réponse |
| Wikimedia | refus 429 |
| Met (recherche par API) | réponse 410 |

Le *Tableau de l'inconstance* de Lancre n'a pas été trouvé dans l'Internet Archive. Seule *L'Incrédulité et mescréance du sortilège* (1622) a été intégrée.

## Originaux en local

```bash
python3 tools/collecte/telecharger.py
```

Le script range les PDF et les images en pleine taille dans `corpus/`, ignoré par Git, avec leur empreinte SHA-256 et leur licence dans `corpus/manifeste.json`.
