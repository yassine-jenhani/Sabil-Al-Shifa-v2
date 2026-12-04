from datetime import date, datetime, timedelta

from app.domain.encouragements import MESSAGES, choisir
from app.domain.plan import cle_prise
from tests.helpers import CONTROLE, cycle_complet, mesure, plan_demo


def test_encouragements_fixes_sans_reproche():
    for msg in MESSAGES.values():
        assert msg["fr"] and msg["tn"]
        assert not any(mot in msg["fr"].lower() for mot in ("oublié", "pas fait", "manqué", "dommage", "devriez"))


def test_encouragement_cycle_complet_ou_merci():
    p = plan_demo()
    dernier = date(2026, 12, 9)
    ancienne = mesure(999, datetime(2026, 11, 1, 8), 140, "a_jeun")
    assert choisir(p, dernier, cycle_complet(CONTROLE) + [ancienne], {}) == "cycle_complet"
    partiel = cycle_complet(CONTROLE)[:7] + [ancienne]
    assert choisir(p, dernier, partiel, {}) == "cycle_merci"


def test_encouragement_premiere_mesure_et_retour():
    p = plan_demo()
    assert choisir(p, date(2026, 11, 20), [mesure(1, datetime(2026, 11, 20, 8), 140, "a_jeun")], {}) == "premiere_mesure"
    mesures = [mesure(1, datetime(2026, 11, 1, 8), 140, "a_jeun"), mesure(2, datetime(2026, 11, 20, 8), 140, "a_jeun")]
    assert choisir(p, date(2026, 11, 20), mesures, {}) == "retour"


def test_encouragement_veille_du_controle():
    assert choisir(plan_demo(), date(2026, 12, 9), [], {}) == "veille_controle"


def test_encouragement_semaine_de_prises_confirmees():
    p = plan_demo(depuis=date(2026, 11, 1))
    jour = date(2026, 11, 7)                                            # 7e jour depuis la saisie du plan
    faites = {cle_prise(x.code, jour - timedelta(days=k), h): "pris"
              for k in range(7) for x in p.prises for h in x.heures}
    assert choisir(p, jour, [], faites) == "semaine_prises"
    faites.pop(cle_prise("comprime_matin", jour, "08:00"))
    assert choisir(p, jour, [], faites) is None                         # une seule prise non confirmée : on ne dit rien


def test_encouragement_aucun_message_un_jour_ordinaire_ou_sans_plan():
    assert choisir(plan_demo(), date(2026, 11, 20), [], {}) is None
    assert choisir(None, date(2026, 11, 20), [], {}) is None
    assert choisir(None, date(2026, 11, 20), [mesure(1, datetime(2026, 11, 20, 8), 140, "a_jeun")], {}) == "premiere_mesure"
