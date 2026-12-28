"""python -m unittest discover -s tools/tiktok"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import analyse
import pipeline


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dossier = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def publication(self, ident, contenu=b"audio", archive=True):
        (self.dossier / f"{ident}.mp3").write_bytes(contenu)
        (self.dossier / f"{ident}.info.json").write_text(json.dumps({"title": ident}), encoding="utf-8")
        if archive:
            with (self.dossier / "archive.txt").open("a") as f:
                f.write(f"tiktok {ident}\n")

    def test_un_mp3_absent_de_l_archive_est_ignore(self):
        self.publication("1")
        self.publication("2", b"partiel", archive=False)
        self.assertEqual([p.stem for p in pipeline.termines(self.dossier)], ["1"])

    def test_inscription_unique_et_doublon_audio(self):
        self.publication("1")
        self.publication("2")
        db = pipeline.ouvrir(self.dossier / "i.sqlite")
        self.assertEqual(pipeline.inscrire(db, "c", self.dossier), 2)
        self.assertEqual(pipeline.inscrire(db, "c", self.dossier), 0)
        self.assertEqual([r["id"] for r in pipeline.a_traiter(db, "transcription", None)], ["1"])
        db.close()

    def test_un_echec_est_repris_puis_abandonne(self):
        self.publication("1")
        db = pipeline.ouvrir(self.dossier / "i.sqlite")
        pipeline.inscrire(db, "c", self.dossier)
        for _ in range(pipeline.ESSAIS_MAX):
            [pub] = pipeline.a_traiter(db, "transcription", None)
            pipeline.echec(db, pub, "transcription", RuntimeError("x"))
        self.assertEqual(pipeline.a_traiter(db, "transcription", None), [])
        db.close()

    def test_une_panne_de_lm_studio_ne_compte_pas_comme_echec(self):
        self.publication("1")
        db = pipeline.ouvrir(self.dossier / "i.sqlite")
        pipeline.inscrire(db, "c", self.dossier)
        pipeline.marquer(db, "c", "1", transcription="fait")

        class Panne:
            reglages = {}
            def preparer(self): pass
            def __call__(self, pub, segments): raise analyse.LMStudioIndisponible("x")

        trans = self.dossier / "c" / "transcriptions" / "1.json"
        pipeline.ecrire(trans, '{"segments": []}')
        with mock.patch.object(pipeline, "DONNEES", self.dossier), self.assertRaises(analyse.LMStudioIndisponible):
            pipeline.analyser(db, Panne(), None)
        self.assertEqual(db.execute("SELECT analyse, essais FROM publications").fetchone()[:], ("a_faire", 0))
        db.close()

    def test_srt(self):
        self.assertIn("01:01:01,500 --> 01:01:02,000",
                      pipeline.srt([{"debut": 3661.5, "fin": 3662, "texte": "a"}]))


class Provenance(unittest.TestCase):
    segments = [{"n": 0, "debut": 0.0, "fin": 2.0, "texte": "Le grimoire d'Honorius."}]

    def element(self, **modifs):
        brut = {"categorie": "grimoire", "nom_audio": "grimoire d'Honorius", "nom_normalise": "",
                "enonce": "cité", "nature": "legende", "segments": [0, 99], **modifs}
        return analyse.sourcer(brut, {"url": "u"}, self.segments, {})

    def test_la_citation_vient_de_la_transcription(self):
        e = self.element()
        self.assertEqual((e["citation"], e["debut"], e["fin"]), ("Le grimoire d'Honorius.", 0.0, 2.0))
        self.assertTrue(e["provenance_verifiee"])
        self.assertFalse(self.element(nom_audio="Picatrix")["provenance_verifiee"])

    def test_le_modele_ne_peut_pas_declarer_un_fait(self):
        self.assertEqual(self.element(nature="fait_documente")["statut"], "affirmation_non_verifiee")

    def test_un_fait_exige_une_source(self):
        cle = analyse.plier("grimoire d'Honorius")
        e = self.element()
        analyse.appliquer_verifications(e, {cle: {"statut": "fait_documente"}})
        self.assertEqual(e["statut"], "legende")
        analyse.appliquer_verifications(e, {cle: {"statut": "fait_documente", "source": "BnF"}})
        self.assertEqual((e["statut"], e["source"]), ("fait_documente", "BnF"))


if __name__ == "__main__":
    unittest.main()
