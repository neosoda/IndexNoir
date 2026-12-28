"""Construit src/content/entites.json à partir des corpus. Idempotent : repart de base.json (les 239 fiches déjà publiées).

Prérequis : python3 tools/collecte/entites/{recuperer,dico,weyer}.py
"""
import json, re, sys, unicodedata
from pathlib import Path
ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[2]
T = RACINE / 'corpus/textes'
sys.path.insert(0, str(ICI))
from dico_selection import charger
from sources import SOURCES

def nu(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c)).lower()
def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', nu(s).replace('œ', 'oe').replace('æ', 'ae')).strip('-')
def tsv(nom):
    return [l.rstrip('\n').split('|') for l in open(ICI / nom) if l.strip() and not l.startswith('#')]

E = {}
def fiche(i, nom, **k):
    e = E.get(i)
    if not e:
        e = E[i] = {'nom': nom, 'variantes': [], 'nature': '', 'categorie': '', 'traditions': [], 'attestations': [], 'relations': [], 'gravure': False, 'aspects': [], 'subordonnes': []}
    for v in k.pop('variantes', []):
        if v and nu(v) != nu(e['nom']) and nu(v) not in map(nu, e['variantes']):
            e['variantes'].append(v)
    for t in k.pop('traditions', []):
        if t not in e['traditions']:
            e['traditions'].append(t)
    for a, v in k.items():
        if v and not e.get(a):
            e[a] = v
    return e
def atteste(i, source, **k):
    k = {a: v for a, v in k.items() if v not in (None, '', [])}
    deja = next((a for a in E[i]['attestations'] if a['source'] == source), None) if i in base and source != 'dico' else None
    if deja is None:
        E[i]['attestations'].append({'source': source, **k})
        return
    if k.get('lecture') and deja.get('texte'):
        return
    if 'repere' in k and 'repere' in deja:
        del k['repere']
    deja.update(k)
def libre(base, suffixe):
    return base if base not in E else f'{base}-{suffixe}'

# ---------- 1. Les fiches déjà publiées (base.json), reprises avec leurs identifiants ----------
base = json.load(open(ICI / 'base.json'))
initial = {i: x for i, x in base.items() if 'notice' in x}  # les 34 notices relues sur le fac-similé
CATEG = {'Esprits aériens': 'esprit', 'Esprits des grimoires': 'demon', 'Anges des heures': 'ange', 'Anges déchus': 'ange-dechu', 'Anges des altitudes': 'ange', 'Figures du Dictionnaire infernal': 'demon', 'Esprits olympiques': 'esprit', 'Anges et archanges': 'ange'}
TRADS = {'Magie salomonienne': 'magie-medievale', 'Démonologie européenne (réception)': 'demonologie-chretienne', 'Apocalyptique juive ancienne (1 Hénoch)': 'juive-apocryphe', 'Magie savante de la Renaissance': 'occultisme-renaissance'}
LUS = {'transcription': 'transcription', 'hérité': 'image'}
def source_de(x):
    if x['doc'] != 'lemegeton-sloane':
        return {'goetia-1916': 'goetia', 'de-praestigiis-daemonum': 'weyer', 'dictionnaire-infernal': 'dico', 'livre-henoch-martin': 'henoch-martin', 'arbatel-1575': 'arbatel'}[x['doc']]
    return next(k for k, m in (('theurgia', 'Theurgia'), ('paulina', 'Paulina'), ('almadel', 'Almadel')) if m in x['repere'])
PUBLIE = {}  # (source, nom) -> identifiant déjà publié
for i, x in base.items():
    e = fiche(i, x['nom'], variantes=x.get('variantes', []), traditions=[TRADS[t] for t in x['traditions']], nature=x['nature'], categorie=CATEG[x['categorie']], commentaire=x['commentaire'])
    e['gravure'] = x.get('gravure', False); e['aspects'] = x.get('aspects', [])
    for k in ('attributs', 'periodes'):
        if x.get(k): e[k] = x[k]
    for r in x.get('relations', []):
        e['relations'].append({'vers': r['vers'].removeprefix('entites/'), 'nature': r['nature'], 'statut': 'hypothese' if r['nature'].startswith('homonyme') else 'croyance'})
    for q in x['sources']:
        src = source_de(q)
        for n in [x['nom'], *x.get('variantes', [])]:
            PUBLIE.setdefault((src, nu(n)), i)
        renvoi = {k: q[k] for k in ('edition', 'repere', 'url') if k in q}
        if src == 'dico':
            atteste(i, 'dico', texte=x['notice'], langue='français', vue=x['vue'], lecture='image', renvois=[renvoi])
        else:
            g = x.get('goetia') if src == 'goetia' else None
            atteste(i, src, repere=q['repere'], vue=q.get('vue'), lecture=LUS[q['verification']], renvois=[renvoi],
                    **({'numero': g['numero'], 'rang': g['rang'], 'legions': g['legions']} if g else {}))
PUBLIE_GOETIA = {x['goetia']['numero']: i for i, x in base.items() if 'goetia' in x}
# Tête du Dictionnaire infernal -> fiche de la Goetia déjà publiée.
ALIAS = {}
for l in tsv('goetia_fr.tsv'):
    for n in (l[1], l[5]):
        if n: ALIAS[nu(n)] = PUBLIE_GOETIA[int(l[0])]
ALIAS['pruflas'] = PUBLIE[('weyer', 'pruflas')]

# ---------- 2. Dictionnaire infernal ----------
FAUTES = {'Azraél': 'Azraël', 'Azraïl': 'Azraïl'}
NOTE_BAS = re.compile(r'\s[1-9] (?=[A-ZÉ])[^.]{0,90}?(?:liv\.|p\. ?\d|ch\.|cap\.|t\. )[^.]{0,40}\.')
def propre(t):
    t = NOTE_BAS.sub('', ' ' + t).strip()
    if len(t) > 900:
        c = max(t.rfind(p, 0, 900) for p in ('. ', '! ', '? ', ' ; '))
        t = t[:c + 1].rstrip(' ;') + ' […]' if c > 300 else t[:880].rsplit(' ', 1)[0] + ' […]'
    return t
CATS = [('ange', r'\b(anges?|archanges?)\b'), ('demon', r'\b(démons?|démone|diables?|enfers?|infernal\w*)\b'), ('fee', r'\b(fées?)\b'),
        ('elementaire', r'\b(élémentaires?|sylphes?|gnomes?|ondins?|salamandres?)\b'), ('lutin', r'\b(lutins?|follets?|nains?|esprits? familiers?)\b'),
        ('revenant', r'\b(fantômes?|spectres?|revenants?|vampires?|larves?)\b'), ('genie', r'\bgénies?\b'), ('divinite', r'\b(dieux?|déesses?|divinités?|idoles?)\b'),
        ('geant', r'\bgéants?\b'), ('creature', r'\b(monstres?|animal|dragon|serpent|cheval)\b'), ('esprit', r'\besprits?\b')]
def categorie(t):
    deb = t[:110].lower()
    trouves = [(m.start(), c) for c, r in CATS if (m := re.search(r, deb))]
    if trouves:
        return min(trouves)[1]
    return 'demon' if re.search(r'\b(prince|duc|marquis|comte|président|chef)\b', deb) else 'esprit'
TRADS = [('nordique', r'scandinav|islandais|runes'), ('perse', r'persan|perses|guèbre|parsis|les mages'), ('indienne', r'indien(?!s occident)|l’inde\b|hindou|malabar|indou'),
    ('asiatique', r'chinois|japon|siamois|kalmouk|tartare|tonquin|pégu|yakout|kamtsch|altaï|moluques|philippines'), ('juive', r'rabbin|juive?s?\b|talmud|hébreux|cabale'),
    ('arabe-islamique', r'musulman|arabes|mahomet|orientaux|turc'), ('greco-romaine', r'grecs?\b|romains|les anciens|païens|grecque|antiquité'), ('egyptienne', r'égypt'),
    ('mesopotamienne', r'chaldéen|assyrien|babylon'), ('biblique', r'écriture sainte|évangile|bible|livre des rois'),
    ('folklore-francais', r'bretagne|breton|france|normandie|auvergne|provence|solognot|poitevin|dauphiné|gascogne|finistère|liége|liège|orléans|blois'),
    ('britannique', r'écoss|irland|anglais|angleterre|pays de galles'), ('germanique', r'allemand|allemagne|westphalie|suisse|prussien|silésie|flamand'),
    ('slave', r'russe|slaves?\b|sarmate|polonais|hongr|russie'), ('celtique', r'celtes|gaulois|druid'), ('amerique', r'amérique|caraïbe|péruvien|huron|iroquois|araucan|mexicain|groenland|esquimau'),
    ('afrique', r'nègres|africain|madagascar|madécasse|cafres|sénégambie|guinée|loango|monomotapa'), ('oceanie', r'otahiti|australie|océan(?:ie|ien)|îles? mariannes|maldives')]
def traditions(t, cat):
    deb = t[:260].lower()
    l = [n for n, r in TRADS if re.search(r, deb)][:3]
    return l or (['demonologie-chretienne'] if cat in ('demon', 'ange') else ['non-precisee'])
NATURE = {'demon': 'Démon', 'ange': 'Ange', 'fee': 'Fée', 'elementaire': 'Esprit élémentaire', 'lutin': 'Lutin ou esprit familier', 'revenant': 'Revenant ou spectre', 'genie': 'Génie', 'divinite': 'Divinité ou idole', 'geant': 'Géant', 'creature': 'Créature légendaire', 'esprit': 'Esprit', 'collectif': 'Notice collective'}
COLLECTIFS = {'Anges', 'Fées', 'Génies', 'Lutins', 'Esprits', 'Démons', 'Revenants', 'Vampires', 'Géants', 'Nains', 'Ogres', 'Fantômes', 'Farfadets', 'Gnomes', 'Sylphes', 'Salamandres', 'Elfes', 'Lamies', 'Larves', 'Lares', 'Lémures', 'Nymphes', 'Succubes', 'Incubes', 'Stryges', 'Satyres', 'Faunes', 'Furies', 'Parques', 'Idoles'}
dico_id = {}
exist_vue = {(x['vue'], nu(x['nom'])): i for i, x in initial.items()}
exist_nom = {nu(v): i for i, x in initial.items() for v in [x['nom'], *x.get('variantes', [])]}
def rattacher(nom, vue):
    for d in (0, -1, 1):
        i = exist_vue.get((vue + d, nu(nom)))
        if i:
            return i
    i = exist_nom.get(nu(nom))
    return i if i and abs(initial[i]['vue'] - vue) <= 1 else None
for n in charger():
    parts = re.split(r' (?:ou|et) ', n['tete'])
    nom = FAUTES.get(parts[0], parts[0]).strip(' -—,.')
    var = [FAUTES.get(p, p) for p in parts[1:]]
    m = re.match(r'ou ([A-ZÉ][\w’\-]+)(?: ou ([A-ZÉ][\w’\-]+))?,? ', n['texte'])
    if m:
        var += [g for g in m.groups() if g]
    deja = rattacher(nom, n['vue']) or ALIAS.get(nu(nom))
    if deja:
        dico_id[nu(nom)] = deja
        fiche(deja, nom, variantes=var)
        if deja not in initial:
            atteste(deja, 'dico', texte=propre(n['texte']), langue='français', vue=n['vue'], lecture='ocr')
        continue
    cat = 'collectif' if nom in COLLECTIFS else categorie(n['texte'])
    i = slug(nom)
    if i in E:
        i = libre(i, str(n['vue'] + 1))
    fiche(i, nom, variantes=var, categorie=cat, traditions=traditions(n['texte'], cat), nature=NATURE[cat])
    atteste(i, 'dico', texte=propre(n['texte']), langue='français', vue=n['vue'], lecture='ocr')
    dico_id.setdefault(nu(nom), i)
    for v in var:
        dico_id.setdefault(nu(v), i)

def cible_dico(cle):
    return cle if cle in base else ALIAS.get(nu(cle)) or dico_id.get(nu(cle))

# ---------- 3. Goetia ----------
GOETIA = {}
WNOM = {}
manques = []
for l in tsv('goetia_fr.tsv'):
    num, nom, rang, leg, _, cle, app, pou = l
    num = int(num)
    if cle and nu(cle) not in dico_id and nu(cle) not in ALIAS:
        manques.append(f'Goetia {num} {nom} : {cle} absent')
    i = PUBLIE_GOETIA[num]
    e = fiche(i, E[i]['nom'], variantes=[nom], nature=rang.capitalize())
    atteste(i, 'goetia', repere=f'{num}{"er" if num == 1 else "e"} esprit', rang=rang, legions=int(leg), apparence=app, pouvoirs=pou, numero=num)
    GOETIA[num] = i

# ---------- 4. Weyer ----------
W = {'Bael': 1, 'Agares': 2, 'Marbas': 5, 'Pruflas': None, 'Amon': 7, 'Barbatos': 8, 'Buer': 10, 'Gusoyn': 11, 'Botis': 17, 'Bathym': 18, 'Pursan': 20, 'Eligor': 15, 'Loray': 14, 'Valefar': 6, 'Morax': 21, 'Ipes': 22, 'Naberus': 24, 'Glasya': 25, 'Zepar': 16, 'Byleth': 13, 'Sytry': 12, 'Paymon': 9, 'Belial': 68, 'Bune': 26, 'Forneus': 30, 'Roneve': 27, 'Berith': 28, 'Astaroth': 29, 'Forras': 31, 'Furfur': 34, 'Marchocias': 35, 'Malphas': 39, 'Vepar': 42, 'Sabnac': 43, 'Sydonay': 32, 'Gaap': 33, 'Chax': 44, 'Pucel': 49, 'Furcas': 50, 'Murmur': 54, 'Caym': 53, 'Raum': 40, 'Halphas': 38, 'Focalor': 41, 'Vine': 45, 'Bifrons': 46, 'Gamygyn': 4, 'Zagan': 61, 'Orias': 59, 'Volac': 62, 'Gomory': 56, 'Decarabia': 69, 'Amduscias': 67, 'Andras': 63, 'Androalphus': 65, 'Oze': 57, 'Aym': 23, 'Orobas': 55, 'Vapula': 60, 'Cimeries': 66, 'Amy': 58, 'Flauros': 64, 'Balam': 51, 'Alocer': 52, 'Zaleos': 19, 'Vual': 47, 'Haagenti': 48, 'Phœnix': 37, 'Stolas': 36}
blocs = [b for b in json.load(open(T / 'weyer.json')) if b]
for nom, num in W.items():
    b = next((b for b in blocs if re.match(rf'^(?:Primus Rex.*?dicitur |Regem |11 )?{nom[:4]}', b) or (nom == 'Bael' and b.startswith('Primus'))), None)
    if b is None and nom == 'Vual':
        b = next(x for x in blocs if x.startswith('Vual'))
    if b is None and nom == 'Balam':
        b = next(x for x in blocs if x.startswith('Bal'))
    if b is None:
        manques.append(f'Weyer {nom} sans texte'); continue
    if num is None:
        i = PUBLIE[('weyer', nu(nom))]
        fiche(i, nom, categorie='demon', traditions=['demonologie-chretienne'], nature='Grand prince et duc', variantes=['Busas'])
    else:
        i = GOETIA[num]
        fiche(i, E[i]['nom'], variantes=[nom])
    atteste(i, 'weyer', texte=b[:700] + (' […]' if len(b) > 700 else ''), langue='latin', nom=nom, lecture='transcription')

# ---------- 5. Theurgia-Goetia ----------
def mot(nom, texte):
    return nu(nom[:5]) in nu(texte)
theu = (T / 'ea_theurgia.txt').read_text()
for chef, rang, direc, sup, troupe, subs in tsv('theurgia.tsv'):
    base_nom = chef.split(' (')[0]
    if not mot(base_nom, theu):
        manques.append(f'Theurgia {base_nom} introuvable')
    i = PUBLIE.get(('theurgia', nu(base_nom))) or libre(slug(base_nom), 'theurgia')
    noms = [s.strip() for s in subs.split(',') if s.strip()]
    for s in noms:
        if not mot(s, theu):
            manques.append(f'Theurgia {base_nom} : {s} introuvable')
    dire = f', sous {sup}' if sup else ''
    res = f'{rang.capitalize()}{", direction : " + direc if direc else ""}{dire}. Troupe : {troupe}.'
    e = fiche(i, base_nom, categorie='esprit', traditions=['magie-medievale'], nature=f'{rang.capitalize()} aérien')
    e['subordonnes'] = [{'source': 'theurgia', 'noms': noms}] if noms else []
    atteste(i, 'theurgia', repere=f'liste de {base_nom}', rang=rang, resume=res)
for chef, rang, direc, sup, troupe, subs in tsv('theurgia.tsv'):
    if sup:
        ici = lambda n: PUBLIE.get(('theurgia', nu(n))) or next(k for k in E if E[k]['nom'] == n and any(a['source'] == 'theurgia' for a in E[k]['attestations']))
        i, j = ici(chef.split(' (')[0]), ici(sup)
        if any(r['vers'] == j for r in E[i]['relations']):
            continue
        E[i]['relations'].append({'vers': j, 'nature': 'sert sous', 'statut': 'croyance'})

# ---------- 6. Traditions diverses ----------
textes = {k: nu(' '.join((T / f).read_text(errors='replace') for f in v['fichier'].split(','))) for k, v in SOURCES.items() if k != 'dico' and v['fichier']}
textes = {k: re.sub(r'\s+', ' ', v) for k, v in textes.items()}
NAT = {'ange-dechu': 'Ange déchu'}
RANGS = {}
MEME = {'michael', 'gabriel', 'raphael', 'uriel'}  # figures que les textes nomment comme les mêmes archanges
for i, nom, var, cat, trad, nat, src, rep, terme, desc in tsv('autres.tsv'):
    if nu(terme) not in textes[src]:
        manques.append(f'{src} : « {terme} » introuvable ({i})')
    # La fiche « armaros » reste à part de « henoch-annaros », renommée Armaros d'après l'édition de 1906.
    publiee = None if i == 'armaros' else PUBLIE.get(('henoch-martin' if src == 'henoch' else src, nu(nom)))
    ident = publiee or (i if i not in E else f'{i}-{src}')
    RANGS.setdefault(i, ident)
    fiche(ident, nom, variantes=[v for v in var.split(';') if v], categorie=cat, traditions=[trad], nature=nat)
    atteste(ident, src, repere=rep, resume=desc)
# Hénoch et Heptameron désignent les mêmes archanges : on rattache les autres attestations.
for i, src, rep, desc in [('michael', 'heptameron', 'Dimanche', 'Premier des trois anges du dimanche.'), ('raphael', 'heptameron', 'Mercredi', 'Premier ange du mercredi.'),
                          ('gabriel', 'heptameron', 'Lundi', 'Premier ange du lundi.'), ('uriel', 'heptameron', 'Samedi', 'Troisième ange du samedi.')]:
    atteste(RANGS[i], src, repere=rep, resume=desc)

# ---------- 7. Sous-ordres déclarés par le Grand Grimoire ----------
SOUS = {'lucifuge': ['bael', 'Aguarès', 'Marbas'], 'satanachia': ['Pruflas', 'amon', 'barbatos'], 'agliarept': ['buer', 'Gusoyn', 'Otis'], 'fleurety': ['bathin', 'Pursan', 'abigor'], 'sargatanas': ['Leraje', 'Valafar', 'Forças'], 'nebiros': ['ipes', 'Nabérus', 'caacrinolaas']}
for chef, l in SOUS.items():
    if chef not in E:
        continue
    for c in l:
        j = cible_dico(c) or (slug(c) if slug(c) in E else None)
        if j:
            E[j]['relations'].append({'vers': chef, 'nature': 'sert sous (Grand Grimoire)', 'statut': 'croyance'})
        else:
            manques.append(f'Grand Grimoire : {c}')

# ---------- 8. Homonymes : signalés, jamais fusionnés ----------
par_nom = {}
for i, e in E.items():
    for v in dict.fromkeys([nu(e['nom'].split(' (')[0]), *map(nu, e['variantes'])]):  # ordre stable
        par_nom.setdefault(v, []).append(i)
for l in par_nom.values():
    l = list(dict.fromkeys(l))
    if 1 < len(l) <= 5:
        for i in l:
            for j in l:
                if i != j and not any(r['vers'] == j for r in E[i]['relations']):
                    E[i]['relations'].append({'vers': j, 'nature': 'homonyme ou variante, identité non établie', 'statut': 'hypothese'})

# ---------- 9. Niveau de documentation ----------
for i, e in E.items():
    a = e['attestations']
    longueur = sum(len(x.get('texte', '') + x.get('resume', '') + x.get('apparence', '') + x.get('pouvoirs', '')) for x in a)
    e['documentation'] = 'developpee' if (len(a) > 1 or longueur > 400) else ('breve' if longueur > 60 else 'mention')
    e['periode'] = min(a, key=lambda x: SOURCES[x['source']]['annee'])['source']
    a.sort(key=lambda x: SOURCES[x['source']]['annee'])

ordre = {k: E[k] for k in sorted(E, key=lambda k: nu(E[k]['nom']))}
for e in ordre.values():
    e.pop('periode')
    for k in ('relations', 'aspects', 'subordonnes', 'variantes'):
        if not e[k]:
            e.pop(k)
# Gravures associées après examen de la page entière (gravures.tsv).
for l in open(ICI / 'gravures.tsv'):
    if l.startswith('#'): continue
    i = l.split('\t')[0]
    if i in E: E[i]['gravure'] = True
    else: manques.append(f'gravure {i} : fiche absente')
# Règle typographique du site : le tiret cadratin des textes anciens est rendu par un demi-cadratin.
ordre = json.loads(json.dumps(ordre, ensure_ascii=False).replace('\u2014', '\u2013'))
# Apostrophe typographique dans les textes rédigés par le site.
for e in ordre.values():
    for o in (e, *e['attestations']):
        for k in ('nature', 'resume', 'apparence', 'pouvoirs'):
            if k in o: o[k] = o[k].replace("'", '\u2019')
json.dump(ordre, open(RACINE / 'src/content/entites.json', 'w'), ensure_ascii=False, indent=1)
import sources  # noqa
json.dump({k: {x: y for x, y in v.items() if x != 'fichier'} for k, v in SOURCES.items()}, open(RACINE / 'src/content/sources.json', 'w'), ensure_ascii=False, indent=1)
# Contrôle : aucune notice d'origine perdue.
for i, x in initial.items():
    assert any(a.get('texte') == x['notice'] and a.get('vue') == x['vue'] for a in E[i]['attestations']), i
    assert E[i]['nom'] == x['nom'] and E[i]['commentaire'] == x['commentaire'], i
from collections import Counter
print(len(ordre), 'fiches ;', sum(len(e['attestations']) for e in ordre.values()), 'attestations ;', sum(len(s['noms']) for e in ordre.values() for s in e.get('subordonnes', [])), 'noms subordonnés')
print(Counter(e['categorie'] for e in ordre.values()).most_common())
print(Counter(e['documentation'] for e in ordre.values()))
print('\n'.join(manques) or 'aucun manque')
