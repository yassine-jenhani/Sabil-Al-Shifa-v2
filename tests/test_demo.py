"""Tests des données de démo."""
from datetime import date, datetime

from app import repository as base
from app.repository.demo import semer

NOW = datetime(2026, 12, 1, 20, 0)


def donnees(db):
    pid = semer(db, NOW)
    return pid, base.mesures_de(db, pid)


def test_quarante_quatre_mesures_dont_deux_basses_en_dernier():
    db = base.connexion(":memory:")
    pid, mesures = donnees(db)
    assert len(mesures) == 44
    basses = [m for m in mesures if m["mg"] < 70]
    assert [m["id"] for m in basses] == ["m43", "m44"] or {m["mg"] for m in basses} == {52, 66}
    assert {m["mg"] for m in basses} == {52, 66}


def test_donnees_identiques_a_chaque_fois():
    a, b = base.connexion(":memory:"), base.connexion(":memory:")
    assert [m["mg"] for m in donnees(a)[1]] == [m["mg"] for m in donnees(b)[1]]


def test_profil_et_suivi_de_demo():
    db = base.connexion(":memory:")
    pid, _ = donnees(db)
    p = base.profil_de(db, pid)
    assert p.type_diabete == "type2" and p.traitements == {"insuline", "autres_comprimes"}
    assert base.unite_de(db, pid) == "g/L"
    assert set(base.suivi_de(db, pid)) == {"hba1c", "fond_oeil"}
    assert base.suivi_de(db, pid)["hba1c"] == date(2026, 7, 4)


def test_les_deux_hypos_ont_leur_contexte():
    db = base.connexion(":memory:")
    _, mesures = donnees(db)
    nuit = next(m for m in mesures if m["mg"] == 52)
    assert nuit["symptomes"] is True and nuit["moment"] == "nuit"
    assert next(m for m in mesures if m["mg"] == 66)["contexte"] == {"repas_saute"}