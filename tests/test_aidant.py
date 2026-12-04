import hashlib
from datetime import date, datetime

from app.domain.aidant import alertes_aidant, empreinte, nouveau_code
from app.domain.plan import cle_prise
from tests.helpers import CONTROLE, cycle_complet, mesure, plan_demo

ALPHABET = set("ABCDEFGHJKMNPQRSTUVWXYZ23456789")                    # sans 0/O ni 1/I/L


# --- Code de l'aidant ------------------------------------------------------------------------------------------
def test_code_aidant_sur_et_empreinte_seulement():
    c = nouveau_code()
    assert len(c) == 10 and c.isalnum() and not set(c) & set("0O1lI")
    assert empreinte(c) == empreinte(c.lower()) and empreinte(c) != c


def test_codes_sans_caracteres_ambigus_et_differents():
    codes = {nouveau_code() for _ in range(200)}
    assert len(codes) == 200 and all(set(c) <= ALPHABET for c in codes)


def test_empreinte_sha256_insensible_a_la_casse_et_aux_espaces():
    assert empreinte("  ab12cd34ef ") == hashlib.sha256(b"AB12CD34EF").hexdigest()


# --- Alertes ---------------------------------------------------------------------------------------------------
def test_alertes_aidant_prise_non_confirmee_valeur_basse_cycle_et_veille():
    p = plan_demo()
    now = datetime(2026, 12, 9, 22, 30)                              # veille du contrôle, après 21 h + 60 min
    mesures = [mesure(1, datetime(2026, 12, 9, 14, 5), 62, "avant_repas")] + \
              [mesure(2, datetime(2026, 12, 8, 7, 0), 140, "a_jeun")]   # hier : seulement 1 mesure sur 5
    faites = {cle_prise("comprime_matin", now.date(), "08:00"): "pris"}
    al = alertes_aidant(p, "Hédi", mesures, faites, now)
    assert [a["type"] for a in al] == ["valeur_basse", "prise_non_confirmee", "cycle_incomplet", "controle_demain"]
    basse = al[0]
    assert basse["gravite"] == "importante" and basse["id"] == "m1"
    assert "ne lui donnez rien à boire ni à manger" in basse["texte"] and "0,62 g/L" in basse["texte"] and "14:05" in basse["texte"]
    prise = al[1]
    assert "Insuline lente" in prise["texte"] and "doubler" in prise["texte"]        # jamais « rattraper » une dose
    cycle = al[2]["texte"]
    assert cycle.startswith("Mesures du contrôle manquantes hier pour Hédi")
    assert "avant le déjeuner, 2 h après le déjeuner, avant le dîner, 2 h après le dîner" in cycle


def test_prise_non_confirmee_apres_le_delai_seulement():
    def insuline(h, m, faites=None, plan=None):
        al = alertes_aidant(plan or plan_demo(), "Hédi", [], faites or {}, datetime(2026, 11, 20, h, m))
        return [a for a in al if a["type"] == "prise_non_confirmee" and "Insuline lente" in a["texte"]]

    assert insuline(21, 30) == [] and insuline(21, 59) == []         # moins de 60 min après 21:00
    assert len(insuline(22, 0)) == 1
    assert insuline(23, 0, {cle_prise("insuline_soir", date(2026, 11, 20), "21:00"): "pris"}) == []
    long = plan_demo(delai_aidant_min=120)                            # délai réglé par le médecin
    assert insuline(22, 30, plan=long) == [] and len(insuline(23, 0, plan=long)) == 1


def test_une_seule_alerte_de_prise_avant_le_delai_de_l_insuline():
    al = alertes_aidant(plan_demo(), "Hédi", [], {}, datetime(2026, 11, 20, 21, 30))
    assert [a["type"] for a in al] == ["prise_non_confirmee"] and "Metformine" in al[0]["texte"]


def test_aucune_alerte_de_prise_avant_la_saisie_du_plan():
    assert alertes_aidant(plan_demo(depuis=date(2026, 11, 25)), "Hédi", [], {}, datetime(2026, 11, 20, 23, 0)) == []


def test_seules_les_valeurs_basses_d_aujourd_hui_alertent():
    now = datetime(2026, 11, 20, 12, 0)

    def types(m):
        return [a["type"] for a in alertes_aidant(plan_demo(), "Hédi", [m], {}, now)]

    assert "valeur_basse" not in types(mesure(1, datetime(2026, 11, 19, 14, 0), 60, "avant_repas"))   # hier
    assert "valeur_basse" not in types(mesure(2, datetime(2026, 11, 20, 8, 0), 70, "a_jeun"))         # 70 n'est pas basse
    assert "valeur_basse" in types(mesure(3, datetime(2026, 11, 20, 8, 0), 69, "a_jeun"))


def test_pas_de_cycle_incomplet_quand_hier_est_complet():
    al = alertes_aidant(plan_demo(), "Hédi", cycle_complet(CONTROLE), {}, datetime(2026, 12, 9, 12, 0))
    types = [a["type"] for a in al]
    assert "cycle_incomplet" not in types and "controle_demain" in types
