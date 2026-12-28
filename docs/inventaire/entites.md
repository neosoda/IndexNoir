# Inventaire des entités

État au 28/12/2026.

## Chiffres

| | Avant | Après |
| --- | --- | --- |
| Fiches | 34 | 843 |
| Attestations (un nom dans un ouvrage) | non suivies | 976 |
| Noms subordonnés conservés sous leur chef | 0 | 477 |
| Gravures | 33 | 61 |
| Fiches citées par au moins deux ouvrages | | 73 |

Fiches : 236 développées, 408 brèves, 199 simples mentions.

Par catégorie : 374 démons, 120 esprits, 70 divinités, 59 génies, 58 anges, 31 fées, 31 lutins, 29 peuples et troupes, 21 anges déchus, 19 créatures, 15 géants, 14 revenants, 2 élémentaires.

Lecture des attestations : 34 relues sur l'image, 569 issues d'une reconnaissance automatique non relue, 69 reprises d'une transcription, 304 résumées par le site.

L'objectif de 1 000 fiches n'est pas atteint. Les 477 noms de troupe n'ont que leur nom : en faire des fiches aurait gonflé le compte sans rien apprendre.

## Ouvrages dépouillés

| Ouvrage | Noms | Portée |
| --- | --- | --- |
| Collin de Plancy, *Dictionnaire infernal*, 1863 | 603 | notices retenues par un tri sur le vocabulaire ; des êtres ont pu être écartés |
| *Goetia* (Lemegeton) | 72 | les 72 esprits |
| Weyer, *Pseudomonarchia*, 1577 | 69 | complet |
| *Testament de Salomon* | 43 | démons nommés et décans |
| *Heptameron* | 41 | anges, rois et ministres des jours |
| *Theurgia-Goetia* | 31 | les chefs, et 477 noms de leurs troupes |
| Hénoch (Charles, 1917) | 27 | veilleurs et archanges |
| *Ars Paulina* | 21 | anges des heures seulement |
| *Grimorium Verum* | 21 | hiérarchie principale |
| Lane (djinns) | 18 | chapitre sur les génies |
| Thompson (Mésopotamie) | 14 | démons principaux |
| *Arbatel* | 7 | les sept esprits olympiques |
| *Grand Grimoire* | 5 | hiérarchie principale |
| Budge (Égypte) | 4 | quelques figures |

Les adresses, éditions et droits sont dans `src/content/sources.json` et sur les pages `/entites/corpus/`.

## Restant à dépouiller

| Ouvrage | État |
| --- | --- |
| *Ars Paulina*, ducs et anges des degrés du zodiaque | texte récupéré |
| *Ars Almadel* | texte récupéré |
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
3. Les 304 résumés français.
4. Les homonymes signalés « identité non établie ».

## Originaux en local

`python3 tools/collecte/entites/recuperer.py` les range dans `corpus/textes/`, hors Git.
