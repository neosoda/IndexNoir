"""Découpe le Dictionnaire infernal de 1863 (OCR Internet Archive) en notices, avec la vue de chacune.
Écrit corpus/textes/dico_notices.json (hors Git)."""
import json, re, xml.etree.ElementTree as ET
from pathlib import Path
RACINE = Path(__file__).resolve().parents[3]
T = RACINE / 'corpus' / 'textes'
pages = ET.parse(T / 'dico1863_djvu.xml').getroot().findall('.//OBJECT')

ENTETE = re.compile(r'^\W*(?:[A-ZÉÈŒÆ0-9]{1,4}\W*)?$|^\s*[—–\-]*\s*\d+\s*[—–\-]*\s*$')
# Une notice commence par un nom capitalisé suivi d'une virgule, d'un point ou d'une parenthèse.
TETE = re.compile(r"^([A-ZÉÈÂÎÔŒÆ][A-Za-zÀ-ÿœæŒÆ'’\-]+(?:[ \-](?:[A-ZÉÈÂÎÔŒ][A-Za-zÀ-ÿœæ'’\-]+|de|des|du|la|le|aux?|d[’'][A-Za-zÀ-ÿ]+))*)\s*(\([^)]{1,60}\))?\s*([,.])\s*(.*)$")

def lignes():
    for i, p in enumerate(pages):
        for par in p.iter('PARAGRAPH'):
            debut = True
            for l in par.iter('LINE'):
                mots = list(l.iter('WORD'))
                if not mots:
                    continue
                t = ' '.join((w.text or '') for w in mots)
                c = [int(float(v)) for v in mots[0].get('coords').split(',')[:4]]
                x = c
                if ENTETE.match(t):
                    continue
                yield i, x, debut, t
                debut = False

notices, cour = [], None
dernier = ''
for vue, x, debut, t in lignes():
    m = TETE.match(t)
    precedent_clos = not dernier or dernier.rstrip().endswith(('.', '»', '!', '?', ':', ')'))
    if m and precedent_clos and len(m.group(1)) > 2:
        if cour:
            notices.append(cour)
        cour = {'tete': m.group(1), 'par': (m.group(2) or '').strip('()'), 'vue': vue, 'xy': [x[0], x[3]], 'lignes': [m.group(4)]}
    elif cour:
        cour['lignes'].append(t)
    dernier = t
notices.append(cour)

def joindre(ls):
    s = ''
    for l in ls:
        l = l.strip()
        if s.endswith(('-', '¬')):
            s = s[:-1] + l
        else:
            s += ' ' + l
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r' ([,.])', r'\1', s)
    s = re.sub(r'\s*([;:!?])', r' \1', s)
    return s.replace("'", '’')

out = [{'tete': n['tete'], 'par': n['par'], 'vue': n['vue'], 'xy': n['xy'], 'texte': joindre(n['lignes'])} for n in notices]
# Têtes de notice que l'OCR a collées à la précédente : « … mort. Azraël ou Azraïl, ange de la mort ».
COLLE = re.compile(r"(?<=[.»] )([A-ZÉ][a-zà-ÿœ\-]{2,}(?: (?:ou|et) [A-ZÉ][a-zà-ÿœ\-]{2,})?), (?=(?:grand|puissant|démon|ange|génie|fée|lutin|l’un des|divinité|dieu |esprit|espèce|fantôme|monstre|géant)\b)")
decoupe = []
for n in out:
    morceaux = COLLE.split(n['texte'])
    n['texte'] = morceaux[0].strip()
    decoupe.append(n)
    for tete, texte in zip(morceaux[1::2], morceaux[2::2]):
        decoupe.append({'tete': tete, 'par': '', 'vue': n['vue'], 'xy': None, 'texte': texte.strip()})
# Coupures relevées à la main sur la page : (notice hôte, début de la notice collée).
for hote, tete in (('Erleursortok', 'Erlik ou Erlig.'), ('Toqui', 'Torngarsuk.')):
    for k, n in enumerate(decoupe):
        a = n['texte'].find(tete)
        if a > 0 and hote in (None, n['tete']):
            suite, n['texte'] = n['texte'][a + len(tete):].strip(), n['texte'][:a].strip()
            decoupe.insert(k + 1, {'tete': tete.rstrip('.'), 'par': '', 'vue': n['vue'], 'xy': None, 'texte': suite})
            break
out = decoupe
json.dump(out, open(T / 'dico_notices.json', 'w'), ensure_ascii=False, indent=0)
print(len(out), 'notices')
