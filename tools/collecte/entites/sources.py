"""Registre des corpus d'où viennent les attestations. Écrit src/content/sources.json."""
import json
from pathlib import Path
RACINE = Path(__file__).resolve().parents[3]
EA = 'https://www.esotericarchives.com'
PD = 'Texte ancien du domaine public ; transcription et notes modernes de J. H. Peterson, citées et liées, non reproduites.'
def s(titre, court, auteur, date, annee, langue, url, edition, droits, fichier, document=None):
    d = dict(titre=titre, court=court, auteur=auteur, date=date, annee=annee, langue=langue, url=url, edition=edition, droits=droits, fichier=fichier, consulte='2026-12-28')
    if document: d['document'] = document
    return d
SOURCES = {
 'henoch': s('Livre d’Hénoch (1 Hénoch), traduction R. H. Charles', 'Hénoch', 'Anonyme', 'IIIe-Ier siècle av. J.-C. ; trad. 1917', -200, 'anglais (d’après l’éthiopien et le grec)', 'https://archive.org/details/book-of-enoch_1917', 'R. H. Charles, 1917', 'Domaine public.', 'enoch.txt'),
 'testament': s('Testament de Salomon', 'Testament de Salomon', 'Anonyme', 'antiquité tardive (datation discutée, Ier-Ve siècle) ; trad. 1898', 300, 'anglais (d’après le grec)', EA + '/solomon/testamen.htm', 'F. C. Conybeare, Jewish Quarterly Review, 1898', PD, 'ea_testamen.txt'),
 'thompson': s('The Devils and Evil Spirits of Babylonia', 'Thompson 1903', 'R. Campbell Thompson', '1903-1904 (tablettes plus anciennes)', -700, 'anglais, assyrien', 'https://archive.org/details/b24876069_0001', 'Londres, Luzac, 1903-1904, 2 volumes', 'Domaine public.', 'thompson1.txt,thompson2.txt'),
 'lane': s('Arabian Society in the Middle Ages', 'Lane 1883', 'Edward William Lane', '1883 (traditions médiévales)', 1000, 'anglais, arabe', 'https://archive.org/details/arabiansocietyin00laneuoft', 'Londres, 1883, publié par S. Lane-Poole', 'Domaine public.', 'lane.txt'),
 'budge': s('The Gods of the Egyptians', 'Budge 1904', 'E. A. Wallis Budge', '1904 (textes pharaoniques)', -1500, 'anglais, égyptien', 'https://archive.org/details/cu31924092320500', 'Londres, Methuen, 1904, 2 volumes. Ouvrage daté : plusieurs lectures ont été corrigées depuis.', 'Domaine public.', 'budge1.txt,budge2.txt'),
 'heptameron': s('Heptameron, ou Éléments magiques', 'Heptameron', 'Attribué à Pietro d’Abano', 'XIIIe-XVIe siècle ; trad. 1655', 1554, 'latin, anglais', EA + '/solomon/heptamer.htm', 'Trad. Robert Turner, 1655', PD, 'ea_heptamer.txt'),
 'arbatel': s('Arbatel De magia veterum', 'Arbatel', 'Anonyme', '1575', 1575, 'latin, anglais', EA + '/solomon/arbatel.htm', 'Bâle, 1575 ; trad. Robert Turner, 1655', PD, 'ea_arbatel.txt', 'arbatel-1575'),
 'weyer': s('Pseudomonarchia Daemonum', 'Weyer', 'Johann Weyer', '1577', 1577, 'latin', EA + '/solomon/weyer.htm', 'Appendice du De praestigiis daemonum, 5e éd., 1577', PD, 'ea_weyer.txt', 'de-praestigiis-daemonum'),
 'theurgia': s('Ars Theurgia-Goetia (Lemegeton, 2e partie)', 'Theurgia-Goetia', 'Anonyme', 'manuscrits du XVIIe siècle', 1650, 'anglais', EA + '/solomon/theurgia.htm', 'Mss Sloane 3825 et apparentés', PD, 'ea_theurgia.txt', 'lemegeton-sloane'),
 'goetia': s('Ars Goetia (Lemegeton, 1re partie)', 'Goetia', 'Anonyme', 'manuscrits du XVIIe siècle', 1650, 'anglais', EA + '/solomon/goetia.htm', 'Mss Sloane 3825 et apparentés ; comparer l’édition de 1904', PD, 'ea_goetia.txt', 'goetia-1916'),
 'paulina': s('Ars Paulina (Lemegeton, 3e partie)', 'Ars Paulina', 'Anonyme', 'manuscrits du XVIIe siècle', 1650, 'anglais', EA + '/solomon/paulina.htm', 'Mss Sloane 3825 et apparentés', PD, 'ea_paulina.txt', 'lemegeton-sloane'),
 'gv': s('Grimorium Verum', 'Grimorium Verum', 'Attribué à Alibeck l’Égyptien', 'XVIIIe siècle ; date de 1517 prétendue', 1760, 'français', EA + '/solomon/gv.htm', 'Éditions françaises du XVIIIe siècle', PD, 'ea_gv.txt'),
 'grand-grimoire': s('Le Grand Grimoire', 'Grand Grimoire', 'Anonyme', 'XVIIIe-XIXe siècle ; date de 1522 prétendue', 1800, 'français', EA + '/solomon/grand.htm', 'Édition française', PD, 'ea_grand.txt'),
 'henoch-martin': s('Le Livre d’Hénoch, traduction François Martin', 'Hénoch, trad. Martin', 'Anonyme ; François Martin et collaborateurs', 'trad. 1906 (texte ancien)', -199, 'français (d’après le guèze)', 'https://archive.org/details/lelivredhnoch00mart', 'Paris, Letouzey et Ané, 1906', 'Domaine public.', '', 'livre-henoch-martin'),
 'almadel': s('Ars Almadel (Lemegeton, 4e partie)', 'Ars Almadel', 'Anonyme', 'manuscrits du XVIIe siècle', 1650, 'anglais', EA + '/solomon/almadel.htm', 'Sloane 3825', PD, 'ea_almadel.txt', 'lemegeton-sloane'),
 'dico': s('Dictionnaire infernal, sixième édition', 'Dictionnaire infernal', 'Jacques Collin de Plancy', '1863', 1863, 'français', 'https://archive.org/details/McGillLibrary-104434-147', 'Paris, Henri Plon, 1863, exemplaire de McGill', 'Œuvre du domaine public. Numérisation de l’université McGill, diffusée par Internet Archive.', 'dico1863.txt', 'dictionnaire-infernal'),
}
if __name__ == '__main__':
    out = {k: {x: y for x, y in v.items() if x != 'fichier'} for k, v in SOURCES.items()}
    json.dump(out, open(RACINE / 'src/content/sources.json', 'w'), ensure_ascii=False, indent=1)
    print(len(out), 'sources')
