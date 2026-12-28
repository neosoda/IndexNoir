"""Transforme les tables du Survey of Scottish Witchcraft (CC BY 4.0) en données du site.

Source : python tools/collecte/acquerir.py survey-scottish-witchcraft
Sorties : src/data/ecosse.json (agrégats), public/donnees/ecosse-accuses.json (une ligne par personne).

Rien n'est déduit : une case vide de la base reste « non renseigné ».
"""
import csv, io, json, math, re, zipfile
from collections import Counter, defaultdict
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SRC = RACINE / "corpus/originaux/survey-scottish-witchcraft"
SCHEMA = (SRC / "witches_schema.sql").read_text("utf-8", errors="replace")
ZIP = zipfile.ZipFile(SRC / "witches_tables.zip")


def table(nom):
    bloc = re.search(rf"CREATE TABLE {nom}\s*\((.*?)\n\)", SCHEMA, re.S).group(1)
    colonnes = [ligne.split()[0] for ligne in bloc.split("\n") if ligne.strip()]
    membre = next(n for n in ZIP.namelist() if n.endswith(f"{nom}.txt"))
    lignes = list(csv.reader(io.TextIOWrapper(ZIP.open(membre), "utf-8-sig", newline="")))
    assert all(len(x) == len(colonnes) for x in lignes), f"{nom} : colonnes et schéma ne concordent pas"
    return [dict(zip(colonnes, x)) for x in lignes]


def annee(date):
    m = re.match(r"(?:\d{1,2}/){0,2}(\d{4})", date or "")
    a = int(m.group(1)) if m else None
    return a if a and 1500 <= a <= 1750 else None


def wgs84(lettres, e, n):
    """Grille britannique vers latitude et longitude, sans changement de datum (écart d'environ 100 m)."""
    l1, l2 = (ord(c) - 65 - (ord(c) > 73) for c in lettres.upper())
    est = (((l1 - 2) % 5) * 5 + l2 % 5) * 100000 + int(e) * 100
    nord = (19 - l1 // 5 * 5 - l2 // 5) * 100000 + int(n) * 100
    a, b, f0, lat0, lon0 = 6377563.396, 6356256.909, 0.9996012717, math.radians(49), math.radians(-2)
    e2, k = 1 - b * b / (a * a), (a - b) / (a + b)
    lat, m = lat0, 0
    while abs(nord + 100000 - m) >= 0.01:
        lat += (nord + 100000 - m) / (a * f0)
        d, s = lat - lat0, lat + lat0
        m = b * f0 * ((1 + k + 1.25 * (k**2 + k**3)) * d - (3 * (k + k**2) + 2.625 * k**3) * math.sin(d) * math.cos(s)
                      + 1.875 * (k**2 + k**3) * math.sin(2 * d) * math.cos(2 * s) - 35 / 24 * k**3 * math.sin(3 * d) * math.cos(3 * s))
    nu = a * f0 / math.sqrt(1 - e2 * math.sin(lat) ** 2)
    rho = a * f0 * (1 - e2) / (1 - e2 * math.sin(lat) ** 2) ** 1.5
    eta2, t, de, sec = nu / rho - 1, math.tan(lat), est - 400000, 1 / math.cos(lat)
    phi = (lat - t / (2 * rho * nu) * de**2 + t / (24 * rho * nu**3) * (5 + 3 * t**2 + eta2 - 9 * t**2 * eta2) * de**4
           - t / (720 * rho * nu**5) * (61 + 90 * t**2 + 45 * t**4) * de**6)
    lam = (lon0 + sec / nu * de - sec / (6 * nu**3) * (nu / rho + 2 * t**2) * de**3
           + sec / (120 * nu**5) * (5 + 28 * t**2 + 24 * t**4) * de**5)
    return round(math.degrees(phi), 4), round(math.degrees(lam), 4)


personnes, affaires, proces = table("WDB_Accused"), table("WDB_Case"), table("WDB_Trial")
par_personne = defaultdict(list)
for c in affaires:
    par_personne[c["AccusedRef"]].append(c)
proces_par_affaire = defaultdict(list)
for p in proces:
    proces_par_affaire[p["CaseRef"]].append(p)

VERDICTS = {"Guilty": "coupable", "Not Guilty": "non coupable", "Not Proven": "non prouvé", "Half Guilty": "partiellement coupable"}
PEINES = {"Execution": "exécution", "Hang": "exécution", "Released": "libération", "Banishment": "bannissement",
          "Declared Fugitive": "déclaré fugitif", "Put to the horn": "mise hors la loi", "Excommunicated": "excommunication",
          "Branded": "marquage", "Prison": "prison", "Public Humiliation": "humiliation publique"}
SEXES = {"Female": "f", "Male": "m"}

paroisses = {x["Parishref"]: x["Parish_Name"] for x in table("WDB_Ref_Parish")}

lignes, comtes = [], defaultdict(lambda: {"n": 0, "points": []})
for x in personnes:
    cas = par_personne.get(x["AccusedRef"], [])
    jugements = [p for c in cas for p in proces_par_affaire.get(c["CaseRef"], [])]
    annees = sorted(a for c in cas if (a := annee(c["Case_date"]) or annee(c["CaseStart_date"])))
    execute = any(p["Execution"] == "1" or p["Sentence"] in ("Execution", "Hang") for p in jugements)
    issues = sorted({PEINES[p["Sentence"]] for p in jugements if p["Sentence"] in PEINES}
                    | {VERDICTS[p["Verdict"]] for p in jugements if p["Verdict"] in VERDICTS}
                    | ({"exécution"} if execute else set()))
    comte = x["Res_county"].strip()
    lignes.append([x["AccusedRef"], f"{x['FirstName']} {x['LastName']}".strip(), SEXES.get(x["Sex"], ""),
                   paroisses.get(x["Res_parish"], ""), comte, annees[0] if annees else None, ", ".join(issues)])
    if comte:
        comtes[comte]["n"] += 1
        if x["Res_NGR_Letters"] and x["Res_NGR_Easting"].isdigit() and x["Res_NGR_Northing"].isdigit():
            comtes[comte]["points"].append(wgs84(x["Res_NGR_Letters"], x["Res_NGR_Easting"], x["Res_NGR_Northing"]))

liste_comtes = []
for nom, c in comtes.items():
    pts = sorted(c["points"])
    centre = None
    if pts:  # médiane : insensible aux quelques coordonnées aberrantes
        centre = [sorted(p[0] for p in pts)[len(pts) // 2], sorted(p[1] for p in pts)[len(pts) // 2]]
    liste_comtes.append({"nom": nom, "n": c["n"], "centre": centre, "localises": len(pts)})

decennies = Counter(a // 10 * 10 for c in affaires if (a := annee(c["Case_date"]) or annee(c["CaseStart_date"])))
THEMES = {"ImplicatedByAnother": "Dénoncé par une autre personne", "Demonic": "Éléments démoniaques", "Maleficium": "Maléfice (dommage causé)",
          "Folk_healing": "Guérison populaire", "Neighbhd_dispute": "Querelle de voisinage", "Consulting": "Consultation d’un praticien",
          "Fairies": "Fées", "UNorthodoxRelPract": "Pratique religieuse non conforme", "Midwifery": "Métier de sage-femme"}
rang = lambda table_, champ: Counter(x[champ] for x in table(table_) if x[champ])

agregats = {
    "source": {"titre": "The Survey of Scottish Witchcraft, 1563-1736", "doi": "https://doi.org/10.7488/ds/100",
               "auteurs": "Julian Goodare, Lauren Martin, Joyce Miller, Louise Yeoman", "licence": "CC BY 4.0"},
    "totaux": {"personnes": len(personnes), "affaires": len(affaires), "proces": len(proces),
               "femmes": sum(x["Sex"] == "Female" for x in personnes), "hommes": sum(x["Sex"] == "Male" for x in personnes),
               "issue_inconnue": sum(not l[6] for l in lignes), "execution_notee": sum("exécution" in l[6] for l in lignes),
               "affaires_sans_date": len(affaires) - sum(decennies.values())},
    "decennies": [[d, decennies.get(d, 0)] for d in range(min(decennies), max(decennies) + 10, 10)],
    "comtes": sorted(liste_comtes, key=lambda c: -c["n"]),
    "themes": sorted(([fr, sum(c[f"{k}_p"] == "1" or c[f"{k}_s"] == "1" for c in affaires)] for k, fr in THEMES.items()), key=lambda t: -t[1]),
    "tortures": rang("WDB_Torture", "Torturetype").most_common(8),
    "epreuves": rang("WDB_Ordeal", "Ordealtype").most_common(8),
    "metamorphoses": rang("WDB_ShapeChanging", "Details").most_common(10),
}
(RACINE / "src/data/ecosse.json").write_text(json.dumps(agregats, ensure_ascii=False, indent=1) + "\n", "utf-8")
sortie = RACINE / "public/donnees/ecosse-accuses.json"
sortie.parent.mkdir(parents=True, exist_ok=True)
sortie.write_text(json.dumps(sorted(lignes, key=lambda l: (l[5] or 9999, l[1])), ensure_ascii=False, separators=(",", ":")), "utf-8")
print(json.dumps(agregats["totaux"], ensure_ascii=False), len(liste_comtes), "comtés")
