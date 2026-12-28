export type Genre = 'documents' | 'personnages' | 'dossiers' | 'glossaire';
export interface Collection {
  slug: string;
  nom: string;
  href: string;
  genre: Genre;
  /** Une phrase, affichée dans les tables. */
  resume: string;
  /** Présentation en tête de salle. */
  intro: string;
  /** Clé dans src/data/images.json. */
  image: string;
  legende: string;
}

export const collections: Collection[] = [
  {
    slug: 'grimoires-manuscrits', nom: 'Grimoires et manuscrits', href: '/collections/grimoires-manuscrits/', genre: 'documents',
    resume: 'Clavicules de Salomon, Lemegeton, livres de colportage : les livres qui prétendaient agir.',
    intro: 'Un grimoire est d’abord un objet copié, vendu, caché, saisi. Les exemplaires réunis ici datent surtout des XVIIe et XVIIIe siècles, même quand leur page de titre annonce le roi Salomon ou l’an 1057. Chaque fiche distingue la date que le livre se donne et celle que lui donnent les catalogues.',
    image: 'd/clavicules-rabbi-salomon-32', legende: '« La grande pentacule de Salomon », Wellcome MS.4661',
  },
  {
    slug: 'demonologie-angelologie', nom: 'Démonologie et angélologie', href: '/collections/demonologie-angelologie/', genre: 'documents',
    resume: 'Inventorier l’enfer et le ciel : traités savants, hiérarchies et réfutations.',
    intro: 'Du XVe au XIXe siècle, théologiens, juges et médecins dressent des inventaires d’esprits. Certains y croient, d’autres les publient pour les ridiculiser, et leurs catalogues finissent copiés par ceux qu’ils combattaient.',
    image: 'd/compendium-rarissimum-40', legende: 'Dagol, « prince des ténèbres », Compendium rarissimum, Wellcome MS.1766',
  },
  {
    slug: 'sorcellerie-proces', nom: 'Sorcellerie et procès historiques', href: '/collections/sorcellerie-proces/', genre: 'documents',
    resume: 'Les manuels des juges, les récits de procès et ceux qui osèrent douter.',
    intro: 'Ces livres ont accompagné des condamnations réelles. Ils sont présentés comme des sources sur la mécanique judiciaire et la peur, avec leurs contradicteurs. Les aveux qu’ils rapportent ont été, pour une large part, obtenus sous la torture ou sous sa menace.',
    image: 'd/compendium-maleficarum-104', legende: 'Gravure du Compendium maleficarum de Guazzo, Milan, 1626',
  },
  {
    slug: 'sceaux-alphabets', nom: 'Sceaux, symboles et alphabets occultes', href: '/collections/sceaux-alphabets/', genre: 'documents',
    resume: 'Pentacles, caractères, écritures célestes et chiffres de diplomates.',
    intro: 'Un même signe peut être une prière, un chiffre secret ou un ornement. Les relevés de cette salle proviennent de pages identifiées, visibles dans le lecteur, jamais de dictionnaires de symboles sans référence.',
    image: 'd/de-occulta-philosophia-288', legende: 'Alphabets thébain, céleste et Malachim, De occulta philosophia, Cologne, 1533',
  },
  {
    slug: 'magie-ceremonielle', nom: 'Magie cérémonielle et rituels historiques', href: '/collections/magie-ceremonielle/', genre: 'documents',
    resume: 'Cercles, heures planétaires, noms divins : la magie comme liturgie.',
    intro: 'La magie rituelle européenne emprunte ses gestes à la liturgie chrétienne, ses noms à l’hébreu et ses calculs à l’astrologie. Les textes sont donnés pour ce qu’ils sont : des documents d’histoire religieuse et intellectuelle.',
    image: 'd/the-magus-256', legende: 'Sceaux des noms de Dieu, The Magus de Francis Barrett, Londres, 1801',
  },
  {
    slug: 'alchimie-hermetisme', nom: 'Alchimie et hermétisme', href: '/collections/alchimie-hermetisme/', genre: 'documents',
    resume: 'Du Pimandre au Mutus liber : la matière mise en images.',
    intro: 'Les alchimistes ont produit certains des plus beaux livres illustrés de l’Europe moderne. Leurs dragons et leurs rois noyés décrivent souvent des opérations de laboratoire, parfois une théologie, quelquefois les deux ensemble.',
    image: 'd/atalanta-fugiens-72', legende: 'Emblème XIV, Atalanta fugiens de Michael Maier, Oppenheim, 1618',
  },
  {
    slug: 'divination-astrologie', nom: 'Divination et astrologie', href: '/collections/divination-astrologie/', genre: 'documents',
    resume: 'Horoscopes princiers, géomancie, livres de sorts et invention du tarot divinatoire.',
    intro: 'L’astrologie fut enseignée à l’université, la géomancie pratiquée à la cour, et le tarot joué trois siècles avant qu’on y lise l’avenir. Cette salle suit les techniques et la date réelle de leur apparition.',
    image: 'd/horoscope-iskandar-189', legende: 'Horoscope du prince Iskandar, Shiraz, 1411, Wellcome MS Persian 474',
  },
  {
    slug: 'artefacts-objets', nom: 'Artefacts et objets rituels', href: '/collections/artefacts-objets/', genre: 'documents',
    resume: 'Amulettes, bols à incantations, rouleaux et chemises : la magie tenue en main.',
    intro: 'Avant le livre, il y a l’objet : posé sur un seuil, pendu à un cou, enterré sous une maison. Les pièces viennent du Metropolitan Museum of Art, dont les notices et photographies sont versées au domaine public.',
    image: 'o/pendentif-pazuzu', legende: 'Pendentif à tête de Pazuzu, vers le VIIIe-VIIe siècle avant notre ère',
  },
  {
    slug: 'personnages', nom: 'Personnages historiques', href: '/personnages/', genre: 'personnages',
    resume: 'Mages, juges, médecins sceptiques, éditeurs et accusés.',
    intro: 'Des vies documentées, sans la légende ou avec elle clairement signalée.',
    image: 'p/portrait-agrippa', legende: 'Heinrich Cornelius Agrippa, gravure sur bois, Wellcome Collection',
  },
  {
    slug: 'societes-secretes', nom: 'Sociétés secrètes', href: '/collections/societes-secretes/', genre: 'documents',
    resume: 'Rose-Croix, francs-maçons, Illuminés : quand le secret se publie.',
    intro: 'Les sociétés secrètes ont laissé surtout des imprimés. Certains fondèrent des institutions réelles, d’autres décrivent une fraternité dont aucune archive ne prouve l’existence avant qu’un livre l’annonce.',
    image: 'd/chymische-hochzeit-8', legende: 'Les Noces chymiques, Strasbourg, 1616',
  },
  {
    slug: 'ouvrages-interdits', nom: 'Ouvrages interdits et censurés', href: '/collections/ouvrages-interdits/', genre: 'documents',
    resume: 'L’Index romain, et les livres que les Églises ont condamnés.',
    intro: 'L’Index librorum prohibitorum, publié à partir de 1559 et abandonné en 1966, a donné son nom à cette bibliothèque. On trouve ici ses éditions, et des livres poursuivis, brûlés ou retirés de la vente.',
    image: 'd/index-benoit-xiv-6', legende: 'Index de Benoît XIV, Rome, 1758',
  },
  {
    slug: 'dossiers-enquete', nom: 'Dossiers d’enquête', href: '/dossiers/', genre: 'dossiers',
    resume: 'Quatre affaires suivies pièce à pièce, avec ce que l’on sait et ce que l’on ignore.',
    intro: 'Chaque dossier part d’une question, réunit les pièces numérisées et s’arrête où les sources s’arrêtent.',
    image: 'd/diables-de-loudun-5', legende: 'Frontispice de l’Histoire des diables de Loudun, Amsterdam, 1716',
  },
  {
    slug: 'glossaire', nom: 'Glossaire', href: '/glossaire/', genre: 'glossaire',
    resume: 'De « abraxas » à « volvelle », les mots du métier.',
    intro: 'Définitions courtes, étymologies attestées, renvois vers les documents.',
    image: 'd/polygraphia-8', legende: 'Page de titre de la Polygraphia de Trithème, 1518',
  },
];

export const collectionParSlug = Object.fromEntries(collections.map((c) => [c.slug, c]));
