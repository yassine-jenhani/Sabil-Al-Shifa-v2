from app.domain.profil import OBJECTIFS, Profil


def test_defauts_egaux_a_l_objectif_standard():
    p = Profil()
    assert p.cible_a_jeun == OBJECTIFS["standard"]["cible"]
    assert p.cible_apres_repas_max == OBJECTIFS["standard"]["apres"]


def test_risque_hypo_et_action_prolongee():
    assert Profil(traitements={"insuline"}).risque_hypo
    assert Profil(traitements={"sulfamides"}).risque_hypo
    assert not Profil(traitements={"regime"}).risque_hypo
    assert not Profil(traitements={"autres_comprimes"}).risque_hypo
    assert Profil(traitements={"sulfamides"}).action_prolongee
    assert not Profil(traitements={"insuline"}).action_prolongee


def test_age():
    assert Profil(annee_naissance=2002).age(2026) == 24
    assert Profil().age(2026) is None


def test_affichage_auto_grand_a_partir_de_65_ans():
    assert Profil(annee_naissance=1950).personnalisation(2026)["affichage"] == "grand"
    assert Profil(annee_naissance=2002).personnalisation(2026)["affichage"] == "standard"
    assert Profil(annee_naissance=2002, affichage="grand").personnalisation(2026)["affichage"] == "grand"


def codes_conseils(profil, nb_aidants=0):
    return [c["code"] for c in profil.personnalisation(2026, nb_aidants)["conseils"]]


def test_conseils():
    assert codes_conseils(Profil(annee_naissance=2012)) == ["mineur"]
    assert codes_conseils(Profil(annee_naissance=2002, vit_seul=True)) == ["ajouter_proche"]
    assert codes_conseils(Profil(annee_naissance=2002, vit_seul=True), nb_aidants=1) == []   # un proche existe déjà
    assert codes_conseils(Profil(annee_naissance=2002)) == []


def test_objectifs_preregles():
    assert OBJECTIFS["strict"]["cible"] == (80, 120) and OBJECTIFS["strict"]["apres"] == 160
    assert OBJECTIFS["standard"]["cible"] == (80, 130) and OBJECTIFS["standard"]["apres"] == 180
    assert OBJECTIFS["allege"]["cible"][1] == 150 and OBJECTIFS["allege"]["apres"] == 200


def test_personnalisation_complements():
    assert Profil().personnalisation(2026)["affichage"] == "standard"             # âge inconnu
    grand = Profil(annee_naissance=1956).personnalisation(2026)
    assert grand["affichage"] == "grand" and grand["parler_en_premier"] is True
    assert Profil(annee_naissance=1956, vit_seul=True).personnalisation(2026, nb_aidants=1)["conseils"] == []
    mineur = Profil(annee_naissance=2012).personnalisation(2026)
    assert mineur["conseils"][0]["code"] == "mineur" and "pédiatre" in mineur["conseils"][0]["texte"]
