from datetime import date, timedelta

from app.domain.suivi import etat_suivi

AUJ = date(2026, 12, 1)


def statuts(dates, type_diabete=None):
    return {x["code"]: x["statut"] for x in etat_suivi(dates, type_diabete, AUJ)}


def test_suivi_rythmes():
    dates = {"hba1c": date(2026, 9, 1), "fond_oeil": date(2025, 10, 1), "pieds": date(2026, 6, 1)}
    e = statuts(dates, "type2")
    assert e["hba1c"] == "a_jour" and e["fond_oeil"] == "a_prevoir" and e["pieds"] == "a_jour" and e["rein"] == "a_renseigner"
    assert "auto_immun" not in e and "auto_immun" in statuts({}, "type1")
    assert etat_suivi(dates, "type2", AUJ)[0]["statut"] == "a_prevoir"      # à prévoir en premier


def test_limite_de_l_intervalle():
    assert statuts({"hba1c": AUJ - timedelta(days=120)})["hba1c"] == "a_jour"
    assert statuts({"hba1c": AUJ - timedelta(days=121)})["hba1c"] == "a_prevoir"


def test_ordre_et_champs():
    ordre = {"a_prevoir": 0, "a_renseigner": 1, "a_jour": 2}
    lignes = etat_suivi({"pieds": AUJ, "hba1c": AUJ - timedelta(days=200)}, None, AUJ)
    rangs = [ordre[x["statut"]] for x in lignes]
    assert rangs == sorted(rangs)
    pieds = next(x for x in lignes if x["code"] == "pieds")
    assert pieds["dernier"] == "2026-12-01" and pieds["jours"] == 0
