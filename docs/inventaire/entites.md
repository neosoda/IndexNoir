# Inventaire des entités

État au 28/12/2026.

## Chiffres

| | Avant cette campagne | Après |
| --- | --- | --- |
| Fiches | 239 | 926 |
| Attestations (un nom dans un ouvrage) | | 1 075 |
| Noms subordonnés conservés sous leur chef | | 477 |
| Gravures locales | 33 | 61 |
| Fiches citées par au moins deux ouvrages | | 83 |

Les 239 fiches publiées auparavant ([lot 1](entites-campagne-2026-12-28.md), [lot 2](entites-lot-2-2026-12-28.md)) gardent leur identifiant, leur commentaire et leurs références. 687 fiches s'ajoutent.

Fiches : 246 développées, 403 brèves, 277 simples mentions.

Par catégorie : 373 démons, 168 esprits, 82 anges, 70 divinités, 59 génies, 33 anges déchus, 31 fées, 31 lutins, 29 peuples et troupes, 19 créatures, 15 géants, 14 revenants, 2 élémentaires.

Lecture des attestations : 34 relues sur l'image, 569 issues d'une reconnaissance automatique non relue, 298 rattachées à une transcription éditée (69 avec le texte cité), 174 résumées par le site.

L'objectif de 1 000 fiches n'est pas atteint. Les 477 noms de troupe n'ont que leur nom : en faire des fiches aurait gonflé le compte sans rien apprendre.

## Ouvrages dépouillés

| Ouvrage | Noms | Portée |
| --- | --- | --- |
| Collin de Plancy, *Dictionnaire infernal*, 1863 | 603 | notices retenues par un tri sur le vocabulaire ; des êtres ont pu être écartés |
| *Goetia* (Lemegeton) | 72 | les 72 esprits |
| Weyer, *Pseudomonarchia*, 1577 | 69 | complet |
| *Testament de Salomon* | 43 | démons nommés et décans |
| *Heptameron* | 41 | anges, rois et ministres des jours |
| *Theurgia-Goetia* | 79 | chefs et ducs, et 477 noms de leurs troupes |
| Hénoch (Charles 1917 et Martin 1906) | 27 | veilleurs et archanges |
| *Ars Paulina* | 25 | anges des heures |
| *Grimorium Verum* | 21 | hiérarchie principale |
| Lane (djinns) | 18 | chapitre sur les génies |
| Thompson (Mésopotamie) | 14 | démons principaux |
| *Arbatel* | 7 | les sept esprits olympiques |
| *Ars Almadel* | 20 | anges des altitudes |
| *Grand Grimoire* | 5 | hiérarchie principale |
| Budge (Égypte) | 4 | quelques figures |

Les adresses, éditions et droits sont dans `src/content/sources.json` et sur les pages `/entites/corpus/`.

## Restant à dépouiller

| Ouvrage | État |
| --- | --- |
| *Ars Paulina*, anges des degrés du zodiaque | texte récupéré |
| *Livre d'Abramelin*, listes d'esprits | texte récupéré |
| *Liber Juratus* | texte récupéré |
| Agrippa, *De occulta philosophia*, livres II et III | texte récupéré |
| *Grimoire d'Honorius* | texte récupéré |
| Sébillot, *Le Folk-lore de France* | tome 1 récupéré, non exploité |
| *Dragon rouge*, *Picatrix*, Clm 849, *Livre des esperitz* | non récupérés |
| *Clavicules de Salomon* | non dépouillées : peu de noms propres suivis d'une description |
| Archives de procès, textes religieux et mythologiques en langue originale, folklore celte, germanique et slave | non commencés |

## Accès non obtenus

| Fonds | Constat |
| --- | --- |
| Gallica | refus 403 |
| Wikimedia Commons et interfaces de Wikisource | refus 429 |

Aucune restriction n'a été contournée. Les textes ont été pris sur Internet Archive et Esoteric Archives.

## À relire en priorité

1. Les 569 notices en reconnaissance automatique, sur le fac-similé.
2. Les catégories et traditions déduites par mots-clés.
3. Les résumés français.
4. Les homonymes signalés « identité non établie ».

## Originaux en local

`python3 tools/collecte/entites/recuperer.py` les range dans `corpus/textes/`, hors Git.
