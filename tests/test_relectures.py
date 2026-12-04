import json

from app.domain.fiches import CODES
from app.services.relectures import charger_relectures


def ecrire(tmp_path, contenu):
    chemin = tmp_path / "relectures.json"
    chemin.write_text(json.dumps(contenu), encoding="utf-8")
    return chemin


def test_relecture_notee(tmp_path):
    chemin = ecrire(tmp_path, {"ramadan": {"relu_par": "Dr Ben Ali", "date": "05/12/2026", "remarques": ""}})
    assert charger_relectures(chemin, CODES) == {"ramadan": "Dr Ben Ali, le 05/12/2026"}


def test_gabarit_vide_ou_incomplet_ne_relit_rien(tmp_path):
    vide = {c: {"relu_par": "", "date": "", "remarques": ""} for c in CODES}
    assert charger_relectures(ecrire(tmp_path, vide), CODES) == {}
    assert charger_relectures(ecrire(tmp_path, {"ramadan": {"relu_par": "Dr X", "date": " "}}), CODES) == {}
    assert charger_relectures(ecrire(tmp_path, {"ramadan": {"relu_par": "", "date": "01/01/2026"}}), CODES) == {}


def test_fiche_inconnue_ignoree(tmp_path):
    chemin = ecrire(tmp_path, {"fiche_inventee": {"relu_par": "Dr X", "date": "01/01/2026"}})
    assert charger_relectures(chemin, CODES) == {}


def test_fichier_absent_ou_casse_ne_relit_rien(tmp_path):
    assert charger_relectures(tmp_path / "absent.json", CODES) == {}
    casse = tmp_path / "casse.json"
    casse.write_text("{ pas du json", encoding="utf-8")
    assert charger_relectures(casse, CODES) == {}

def test_fichier_mal_forme_ne_fait_pas_planter(tmp_path):
    bon = {"relu_par": "Dr X", "date": "01/01/2026"}
    assert charger_relectures(ecrire(tmp_path, [1, 2]), CODES) == {}                       # racine : une liste
    assert charger_relectures(ecrire(tmp_path, {"ramadan": None, "sport": bon}), CODES) == {"sport": "Dr X, le 01/01/2026"}
    assert charger_relectures(ecrire(tmp_path, {"ramadan": {"relu_par": 12, "date": "05/12/2026"}}), CODES) == {}
    espaces = {"ramadan": {"relu_par": "  Dr Ben Ali ", "date": " 05/12/2026 "}}
    assert charger_relectures(ecrire(tmp_path, espaces), CODES) == {"ramadan": "Dr Ben Ali, le 05/12/2026"}