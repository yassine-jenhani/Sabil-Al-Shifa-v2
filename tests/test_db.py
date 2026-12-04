"""Tests de la couche SQLite, sur une base en mémoire."""
from datetime import date, datetime

import pytest

from app import repository as base

NOW = datetime(2026, 12, 1, 20, 0)


@pytest.fixture
def db():
    return base.connexion(":memory:")


def test_schema_sans_photo(db):
    colonnes = {r["name"] for t in ("patient", "mesure", "contexte") for r in db.execute(f"PRAGMA table_info({t})")}
    assert not {c for c in colonnes if "photo" in c or "image" in c}


def test_patient_inconnu(db):
    assert base.profil_de(db, 999) is None
    assert base.prenom_de(db, 999) is None


def test_creer_patient_et_profil_par_defaut(db):
    pid = base.creer_patient(db, prenom="Hédi", traitements={"insuline"})
    p = base.profil_de(db, pid)
    assert p.traitements == {"insuline"} and p.objectif == "standard"
    assert base.unite_de(db, pid) is None
    assert base.prenom_de(db, pid) == "Hédi"


def test_mise_a_jour_partielle_ne_touche_pas_le_reste(db):
    pid = base.creer_patient(db, traitements={"insuline"})
    base.mettre_a_jour_profil(db, pid, unite="g/L")
    assert base.unite_de(db, pid) == "g/L"
    assert base.profil_de(db, pid).traitements == {"insuline"}


def test_objectif_applique_ses_bornes_sauf_bornes_explicites(db):
    pid = base.creer_patient(db)
    base.mettre_a_jour_profil(db, pid, objectif="strict", cible_max=125)
    p = base.profil_de(db, pid)
    assert p.objectif == "strict" and p.cible_a_jeun[1] == 125

def test_unite_patient_inconnu(db):
    assert base.unite_de(db, 999) is None
    
def test_objectif_inconnu_refuse(db):
    pid = base.creer_patient(db)
    with pytest.raises(ValueError):
        base.mettre_a_jour_profil(db, pid, objectif="nimporte")


def test_mesure_et_contexte(db):
    pid = base.creer_patient(db)
    mid = base.ajouter_mesure(db, pid, NOW, 62, "a_jeun", contexte={"tremblements_sueurs"}, symptomes=True)
    (m,) = base.mesures_de(db, pid)
    assert m["id"] == f"m{mid}" and m["mg"] == 62 and m["contexte"] == {"tremblements_sueurs"}
    assert m["date"] == NOW and m["symptomes"] is True and m["corrige"] is False


def test_mesures_triees_et_propres_au_patient(db):
    a, b = base.creer_patient(db), base.creer_patient(db)
    base.ajouter_mesure(db, a, datetime(2026, 12, 2, 8, 0), 100, "a_jeun")
    base.ajouter_mesure(db, a, datetime(2026, 12, 1, 8, 0), 90, "a_jeun")
    base.ajouter_mesure(db, b, NOW, 200, "apres_repas")
    assert [m["mg"] for m in base.mesures_de(db, a)] == [90, 100]
    assert [m["mg"] for m in base.mesures_de(db, b)] == [200]


def test_suivi_remplace_la_date(db):
    pid = base.creer_patient(db)
    base.noter_suivi(db, pid, "hba1c", date(2026, 1, 1))
    base.noter_suivi(db, pid, "hba1c", date(2026, 6, 1))
    assert base.suivi_de(db, pid) == {"hba1c": date(2026, 6, 1)}


def test_cle_etrangere_active(db):
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):
        base.ajouter_mesure(db, 999, NOW, 100, "a_jeun")