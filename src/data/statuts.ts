/** Statuts épistémiques. Le signe typographique est toujours accompagné de son libellé. */
export const statuts = {
  fait: { signe: '¶', nom: 'Fait établi', sens: 'Attesté par un document daté, consultable, ou par le consensus des historiens.' },
  croyance: { signe: '※', nom: 'Croyance attestée', sens: 'Des personnes l’ont cru ou enseigné, et une source le prouve. Le contenu de la croyance n’est pas affirmé.' },
  legende: { signe: '†', nom: 'Légende', sens: 'Récit tardif ou sans source contemporaine, rapporté parce qu’il a eu des effets.' },
  interpretation: { signe: '§', nom: 'Interprétation', sens: 'Lecture proposée par un historien ou par la tradition savante, discutable.' },
  hypothese: { signe: '?', nom: 'Hypothèse', sens: 'Attribution ou datation non démontrée, que les catalogues signalent comme telle.' },
} as const;
export type Statut = keyof typeof statuts;
