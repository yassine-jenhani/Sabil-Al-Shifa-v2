from app.domain.medicaments import CLASSES, INDEX, NOMS, classer, profil_depuis_noms
from app.domain.profil import Profil


def test_glinide_est_a_risque_d_hypo():
    t, _, inconnus = profil_depuis_noms(["Novonorm 1 mg", "Daonil 5mg", "Glucophage 1000", "Lantus", "Zzzxyl"])
    assert t == {"sulfamides", "autres_comprimes", "insuline"} and inconnus == ["Zzzxyl"]
    assert Profil(traitements={"sulfamides"}).risque_hypo
    assert profil_depuis_noms(["Glucovance"])[0] == {"sulfamides", "autres_comprimes"}       # metformine + sulfamide
    assert profil_depuis_noms(["Januvia", "Jardiance", "Victoza"])[0] == {"autres_comprimes"}  # pas d'hypo à eux seuls
    assert classer("DIAMICRON LM 60") == "sulfamide" and classer("glucophage") == "metformine" and classer("???") is None


def test_un_nom_proche_n_est_jamais_devine():
    assert classer("Glucophagee") is None


def test_table_coherente():
    assert set(NOMS) == set(CLASSES)                                  # chaque classe de NOMS est décrite dans CLASSES
    assert sum(len(v) for v in NOMS.values()) == len(INDEX)           # aucun nom n'apparaît dans deux classes

def test_dose_collee_ou_avant_le_nom():
    assert classer("2 Glucor") == "acarbose"
    assert classer("Daonil5mg") == "sulfamide"
    assert classer("Lantus 100 UI/ml") == "insuline"
