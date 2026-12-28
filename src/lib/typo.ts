/** Espaces insécables du français : devant ; : ! ? et à l'intérieur des guillemets. */
export const fr = (t: string) => t.replace(/ ([;:!?»])/g, '\u00a0$1').replace(/« /g, '«\u00a0').replace(/([\d]) (?=(?:000|légions|documents|vues)\b)/g, '$1\u00a0');
/** Date placée après une virgule : « Vers 1280 » devient « vers 1280 ». */
export const suite = (d: string) => d.replace(/^(Vers|Fin|Milieu|Début|Après|Avant|Entre|Première|Seconde|Copie)/, (m) => m.toLowerCase());
