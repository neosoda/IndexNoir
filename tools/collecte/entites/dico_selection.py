"""Choix, parmi les notices du Dictionnaire infernal, de celles qui décrivent un être.
La liste a été relue tête par tête : les personnes, lieux, pratiques et ouvrages sont écartés."""
import json, re
from pathlib import Path
RACINE = Path(__file__).resolve().parents[3]

# Début de notice qui désigne un être.
ETRE = re.compile(r"^.{0,45}?\b(démons?|démone|diables?|anges?|archange|esprits?|génies?|fées?|lutins?|follets?|ogres?|fantômes?|spectres?|monstres?|vampires?|divinités?|dieux?|déesse|goules?|larves?|sylphes?|gnomes?|ondins?|salamandres?|nains?|géants?|dragons?|idoles?|revenants?|animal fabuleux|grand-duc|grand duc|marquis|prince|chef|président|comte|duc)\b", re.I)

ECARTER = set("""
Abalam= Alexandre Alléluia Anderson Argens Argent Arius Arnold Asgard Assassinat Attila Bayerin Beauchamp Bélier Binet Biscar Bodry Bonsovanis
Démon Borgia Bosc Bousanthropie Brizomantie Bugnot Byron Campanella Campbell Cerdon Cicéron Citation Clèves Cœlicoles Compitales Cosingas Côte Crachat Culte Curtius
Dévouement Démonocratie Démonolâtrie Démonologie Démonomancie Démons Desbordes Despilliers Digonnet Discours Emma Enrico Envie Évocations Excréments Exorcisme
Godwin Grimoire Gudeman Hamlet Héliodore Hongrois Hubner Hugues Idoles Insensibilité Invocations Karcist Kurdes Lazare Leaupartie Legendre Leleu Lizabet Louviers
Mammouth Marat Marguerite Marie Mariagrane Méchant Mensonge Messa-Hala Mirville Moiset Momies Monde Montan Montézuma Mouche Mouton Mulet Othon Pet Pollier Pont
Rambouillet Regensberg Remords Sabbat Saint-Aubin Scandinaves Sermons Sortons Soulié Souvigny Stumf Taciturnité Tatien Tentations Tératoscopie Tonnerre Wiclef
Zacharie Zoaphité Diave Cippus Barron Voy Mais Ascaroth= Apocalypse Lune Argile
""".split())
# Titres retenus alors que la notice ne commence pas par un mot d'être.
AJOUTER = set("""
Adramelech Ascaroth Beyrevra Bîlis Bonnes Caacrinolaas Carmentes Chahriver Cyclopes Daroudji Deber Égérie Éons Erouniakcha Fairfolks Holda Horey Jormungandur
Paymon Pursan Marthym Amoymon Annabry Balan Flauros Focalor Adès Caron Gurme Helhest Pluton Pocel Yen-vang Morgane Kleudde Kurgon Lanthila Léviathan Lilith Mastiphal Melek-al-Mout Mimer Nagual Nahama Norsgubb Oromaze Scheithan Silènes Sotray Stryges Syrènes Tylwyth-Teg
Vampires Azraél Gello Basilic Larves Licorne Katakhanès Malatasca Erlik Torngarsuk
""".split())

def charger():
    d = json.load(open(RACINE / 'corpus/textes/dico_notices.json'))
    out, vus = [], set()
    for n in d[4:]:
        t = n['tete']
        cle = t.split(' ou ')[0]
        if t in ECARTER or cle in ECARTER:
            continue
        if not (ETRE.search(n['texte']) or cle in AJOUTER):
            continue
        if re.match(r'^(Voy|Voyez)\b', n['texte']) or len(n['texte']) < 25:
            continue
        if (cle, n['vue']) in vus:
            continue
        vus.add((cle, n['vue']))
        out.append(n)
    return out
if __name__ == '__main__':
    l = charger(); print(len(l))
