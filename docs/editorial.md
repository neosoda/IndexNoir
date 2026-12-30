# Guide éditorial

## Ce qui entre dans l'Index

Un document entre s'il est conservé ou catalogué par une institution identifiée, avec une cote ou une notice consultable. On ne cite que ce que l'on a pu ouvrir. Un document utile mais inaccessible reçoit une fiche sans image, qui le dit.

## Vérifier avant d'écrire

1. Ouvrir la notice de l'établissement et noter la cote, la date et les droits déclarés.
2. Ouvrir le fac-similé et **regarder chaque vue citée**. Le contrôle automatique vérifie qu'une vue existe, pas ce qu'elle montre.
3. Rédiger la légende à partir de l'image : titre gravé, inscription, ou description neutre.
4. Donner un statut à chaque affirmation discutable.

Le point 2 vient d'une erreur réelle. Pendant la réalisation, une relecture image par image a trouvé une trentaine de légendes fausses ou trop vagues. Une planche de caractères géomantiques passait par exemple pour un alphabet. Elles ont été corrigées.

## Les cinq statuts

| Signe | Statut | Emploi |
| --- | --- | --- |
| ¶ | fait établi | daté, attesté par une source ou par le consensus des historiens |
| ※ | croyance attestée | des gens l'ont cru, une source le prouve ; le contenu n'est pas affirmé |
| † | légende | récit tardif ou sans source contemporaine |
| § | interprétation | lecture proposée par un historien ou une tradition savante |
| ? | hypothèse | datation ou attribution non démontrée |

## Transcriptions et traductions

- Lire sur l'image, jamais sur une reconnaissance automatique non relue.
- Exception pour l'encyclopédie des entités : les notices brèves du *Dictionnaire infernal* sont reprises de la reconnaissance automatique d'Internet Archive, sans relecture. Chacune porte la mention « non relu » et un lien vers la page. Une notice relue sur l'image passe en `lecture: "image"`.
- Résoudre les abréviations, garder l'orthographe, et le dire dans la note du passage.
- Une traduction du site est signée comme telle et mentionne l'assistance d'une IA.
- Une lecture incertaine est signalée. On ne complète pas une lacune.

## Entités

- Une fiche réunit des attestations, une par ouvrage. Les descriptions, rangs et légions ne sont jamais fondus en un seul.
- Deux noms proches ne sont pas le même être. Un rapprochement non démontré est un lien de statut « hypothèse ».
- Un nom cité sans description reste un nom : il figure dans la troupe de son chef, sans fiche.
- Aucun champ n'est complété de mémoire. Ce que la source ne dit pas reste vide.
- Une gravure n'est associée à un nom qu'après examen de la page entière : le cadre repéré par le logiciel appartient souvent à la notice voisine.
- Une divinité ancienne est classée « divinité », pas « démon ».
- Les citations gardent leur ponctuation, sauf le tiret long, remplacé par un tiret moyen.

## Résumés du contenu

- Tout manuscrit ou imprimé sans passage transcrit a un résumé dans `src/content/resumes.json`. `npm run verifier` le contrôle. Trois feuillets peints en sont dispensés : leur fiche les décrit.
- Dire sur quoi le résumé s'appuie : `ouvrage` (tables, titres et pages du volume), `notice` (la description de l'établissement), `oeuvre` (ce que l'on sait du texte par ses éditions et les études). La page l'affiche.
- Chaque vue citée est regardée. Comme partout dans les données, elle se compte à partir de zéro.
- Rapporter ce que le livre affirme sans le reprendre à son compte, et ne donner ni recette ni marche à suivre.
- Quand un passage est transcrit, retirer le résumé.

## Reconstitutions et IA

- Aucune image de document n'est générée, retouchée ou complétée. Les gravures du *Dictionnaire infernal* sont détourées : le trait n'est pas redessiné.
- Une reconstitution porte le mot « reconstitution » à l'endroit où on la voit.
- Les textes ont été rédigés avec une IA. La page [Méthode](../src/pages/methode/index.astro) le dit aux lecteurs. Aucun comité scientifique ne les a relus.

## Droits

Une image n'est copiée dans le dépôt que si l'établissement la place dans le domaine public ou sous CC0. Dans les autres cas (Vaticane, ProQuest, Bodleian, e-codices, mention « non commercial » à Munich, CC BY), elle est affichée depuis son serveur ou seulement liée.

Exception admise (décision du 28/12/2026) : les vues d'ouvrages anciens numérisés sur l'Internet Archive sans licence déclarée (microfilms, bibliothèques universitaires) peuvent être copiées dans le dépôt. La fiche le dit : « sans licence déclarée ». Elle ne s'étend ni aux licences restrictives ni aux établissements cités ci-dessus.

## Se méfier du titre et de la date

- La date imprimée va dans `date_pretendue`, celle du catalogue dans `date`. Le *Dragon rouge* affiche 1521 pour un livre du XIXe siècle.
- Ouvrir le volume au-delà du titre. L'exemplaire Wellcome du *Grimoire du pape Honorius* contient *Le Grand Grimoire*, avec les planches d'un autre livre.
- Une même œuvre reliée à la suite d'une autre reste dans la même fiche : la *Poule noire* est dans celle du *Dragon rouge*.

## Où chercher

| Fonds | Intérêt | Accès constaté le 28/12/2026 |
| --- | --- | --- |
| [Wellcome Collection](https://wellcomecollection.org) | magie, alchimie, livres de secrets | ouvert, IIIF, domaine public |
| [Internet Archive](https://archive.org) | éditions anciennes | ouvert, IIIF |
| [Biblissima](https://portail.biblissima.fr) | manuscrits médiévaux, notices | ouvert |
| [Bibliothèque de Munich](https://www.digitale-sammlungen.de) | nécromancie médiévale | les droits se lisent notice par notice : marque du domaine public sur Clm 849, « non commercial » sur la *Cautio criminalis* |
| [Library of Congress, API](https://www.loc.gov) | fonds japonais en domaine public | ouvert avec `?fo=json` |
| [Edinburgh DataShare](https://datashare.ed.ac.uk) | base des accusés d'Écosse | ouvert, CC BY 4.0 |
| [Gallica](https://gallica.bnf.fr) | grimoires français, manuscrits | refuse la consultation automatique |
| [HathiTrust](https://www.hathitrust.org) | éditions anciennes | refuse la consultation automatique |
| [British Library](https://www.bl.uk) | manuscrits magiques | sans réponse lors de l'essai |
| [Bodléienne](https://digital.bodleian.ox.ac.uk), [e-codices](https://www.e-codices.unifr.ch), [HAL](https://hal.science), [Persée](https://www.persee.fr) | manuscrits, recherche | site joignable, fonds à explorer |
| [Bibliothèques virtuelles humanistes](https://www.bvh.univ-tours.fr) | traités de la Renaissance | sans réponse lors de l'essai |

## Écrire

Phrases courtes, pas de sensationnel, pas de tiret cadratin. On nomme les personnes, y compris les accusés. On ne donne pas de mode d'emploi.

## Limites connues

- Campagne du 28 décembre : les fiches ont été rédigées par une IA et n'ont pas été relues par une personne. Les vues citées ont été regardées ; le contexte historique repose en partie sur des connaissances générales, pas sur des ouvrages ouverts pendant la campagne. Les références de bibliographie renvoient à des lectures, elles n'ont pas été reconsultées.
- Plusieurs numérisations d'Internet Archive n'indiquent aucun droit. L'ancienneté de l'ouvrage fonde la copie locale ; la fiche le dit.
- Gallica, la British Library, le British Museum et la Library of Congress n'autorisent pas la consultation automatique : leurs documents sont cités ou liés, pas affichés.
- Sans image à ce jour : le *Lemegeton* (British Library, Sloane), le *Tableau de l'inconstance* de Pierre de Lancre, et trois manuscrits de la Bibliothèque nationale de France (Italien 1524, Latin 17871, Français 24245), décrits d'après leurs notices et la recherche.
- Le texte extrait par `traiter.py` (OCR des établissements, transcriptions participatives) n'est ni relu ni publié.
- Les légendes du kodama et la traduction du japonais sont à faire relire par un japonisant.
- Les biographies des vingt personnages ajoutés le 28/12/2026 reposent en partie sur des connaissances générales, non sur des ouvrages ouverts pendant la campagne. Les références modernes ajoutées à la bibliographie n'ont pas été lues : elles orientent, elles ne prouvent pas. Toutes n'ont pas pu être vérifiées dans un catalogue.
- 58 passages sont transcrits. Le reste des volumes ne l'est pas, et la recherche ne porte que sur ces passages et sur les textes du site.
- 120 documents sans transcription ont un résumé de leur contenu. Aucun de ces volumes n'a été lu en entier. Les résumés marqués `oeuvre` reposent sur des connaissances générales et non sur une lecture de l'exemplaire. Un spécialiste devrait les relire.
- Les passages de la *Gemma Sapientiae* sont lus sur une écriture gothique cursive. Un paléographe devrait les relire.
- Les notices des objets du Met s'appuient sur les données ouvertes du musée et sur l'image. Ses pages web, qui refusent les accès automatisés, n'ont pas été consultées.
- Entités : les résumés en français (apparence, pouvoirs, descriptions tirées de sources anglaises ou latines) ont été rédigés par une IA et n'ont pas été relus. La présence de chaque nom dans son texte a été contrôlée par programme, parfois sur un radical court ; le contenu des résumés ne l'a pas été.
- Entités : le classement par catégorie et par tradition des notices du *Dictionnaire infernal* est déduit de mots-clés. 111 fiches ont une tradition « non précisée », et des erreurs de classement sont probables.
- Entités : Budge, Lane et Thompson datent du XIXe siècle et de 1903. L'assyriologie et l'égyptologie ont changé depuis.
- La collection est surtout européenne, et penche vers les fonds de la Wellcome Collection.

## Entités : attestations multisources (28/12/2026)

Les 34 fiches antérieures conservent leurs identifiants, notices et vues. Les nouvelles notices reposent sur des transcriptions d’éditions historiques consultées (Goetia 1916, Arbatel 1575, 1 Hénoch dans la traduction Martin de 1906), et non sur une nouvelle inspection des fac-similés. Une référence héritée reste identifiée comme telle. La période désigne la tradition textuelle ou l’édition citée, pas nécessairement la première attestation. Les formes et les fonctions sont des mots-clés documentaires, non des pouvoirs établis. Les variantes incertaines d’Hénoch restent à confronter, notamment Asaël/Azazel et Ramiel/Remeiel. Aucun visuel inédit n’est déclaré vérifié. La liste n’est pas un catalogue exhaustif des traditions.

## Deuxième campagne : Lemegeton et Weyer (28/12/2026)

Les folios cités sont ceux de la transcription de Sloane 3825 par Joseph H. Peterson, non des vues examinées dans le lecteur. Les noms et les données de classement sont relevés dans les textes historiques ; aucun passage, dessin ou traduction protégés de l’édition moderne n’est reproduit. Les homonymes provenant de catalogues différents sont distingués en fiches d’attestation, et liés lorsque leur nom coïncide. Gabriel reçoit une attestation supplémentaire explicitement limitée au rapprochement nominal. Les 48 ducs des quatre empereurs ont des notices brèves : aucune biographie ni attribution individuelle n’est inventée. Les 69 numéros de Weyer sont couverts par des références de paragraphe ; les numéros de Goetia et Weyer sont indépendants. Les 239 fiches ne constituent donc pas une affirmation de 239 identités surnaturelles distinctes.

## Iconographie des entités

Les fiches distinguent représentation historique, sceau ou caractère, mention du nom et document de contexte. Les sceaux de la *Goetia*, les caractères de l’*Arbatel* et les passages du *Livre d’Hénoch* sont découpés dans les fac-similés (`tools/collecte/illustrations.py`) et priment sur une image distante. Un passage où le nom est imprimé n’est pas un portrait et le dit. Les œuvres plus tardives sont datées ou contextualisées. Une page de titre ou une planche collective ne vaut pas portrait individuel. Une image indisponible ou non identifiée reste signalée. Les titres des images distantes Commons sont relevés dans les catalogues et la fiche lie leur notice de droits. La collecte et la vérification des fichiers sont détaillées dans l’inventaire iconographique.

Certaines fiches dépourvues d’iconographie présentent une interprétation contemporaine générée par IA, légendée comme telle. Le dessin reprend le style de la gravure ancienne et peut librement évoquer le sujet quand la notice est peu détaillée. Ces illustrations figurent dans `public/img/g/` et sont indexées dans `src/data/entites-illustrations-generees.json`.
