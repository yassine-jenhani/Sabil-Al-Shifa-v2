import re

from app.domain.messages_fixes import MESSAGES, alertes_lecteur, alertes_pour, texte_hypo_aidant


def test_messages_fixes_contenu():
    assert "15 à 20 g" in MESSAGES["hypo"]["texte"] and "15 minutes" in MESSAGES["hypo"]["texte"]
    for nom, m in MESSAGES.items():
        assert m["motif"] and m["valide_par"], nom                    # chaque texte a un motif et un relecteur à remplir
        assert not re.search(r"augmentez|diminuez|injectez|\bunités? d'insuline|\bUI\b", m["texte"], re.IGNORECASE), nom   # jamais de dose
    assert "glucagon" not in " ".join(m["texte"].lower() for m in MESSAGES.values())


def test_hypo_sous_sulfamide_avec_aide():
    a = alertes_pour(50, ["aide_tierce"], {"sulfamides"})
    assert "très basse" in a[0] and any("plusieurs heures" in x for x in a) and any("besoin d'aide" in x for x in a)


def test_seuils_hyperglycemie():
    assert alertes_pour(249, [], {"insuline"}) == []
    assert alertes_pour(250, [], {"insuline"})[0].startswith("Votre glycémie dépasse 2,50 g/L")
    assert alertes_pour(260, [], {"regime"}) == []                    # seuil cétose : seulement sous insuline
    tres_haute = alertes_pour(300, [], {"insuline"})
    assert len(tres_haute) == 1 and tres_haute[0].startswith("Votre valeur est très élevée")


def test_symptomes_sans_valeur_basse():
    assert alertes_pour(100, ["tremblements_sueurs"])[0].startswith("Vous signalez des signes")
    assert not any("Vous signalez" in x for x in alertes_pour(60, ["tremblements_sueurs"]))   # le message hypo suffit


def test_malade_et_question_medecin():
    assert "malade" in alertes_pour(110, ["malade"])[0]
    assert alertes_pour(110, ["question_medecin"])[0].startswith("Je ne peux pas vous conseiller")


def test_alertes_lecteur():
    assert "HI" in alertes_lecteur("HI")[0] and "LO" in alertes_lecteur("LO")[0]
    assert alertes_lecteur(None) == []


def test_texte_hypo_aidant():
    t = texte_hypo_aidant("Sam", "07:30", 0.62)
    assert "Sam" in t and "0,62 g/L" in t and "ne lui donnez rien" in t and "190" in t

def test_tres_haute_oriente_selon_les_signes_pas_selon_le_chiffre_seul():
    t = MESSAGES["tres_haute"]["texte"]
    assert "Contactez votre médecin aujourd'hui" not in t
    assert "urgences" in t and "respirez mal" in t and "si vos valeurs restent élevées" in t
    assert alertes_pour(320, [], {"insuline"})[0] == t
