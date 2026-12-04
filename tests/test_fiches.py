import json
import re
from pathlib import Path

from app.domain.fiches import (
    A_RELIRE,
    CODES,
    FICHES,
    MOTS,
    NON_RELUE,
    REFUS,
    SANS_FICHE,
    ChoixFiche,
    par_mots_cles,
    repondre,
)

RACINE = Path(__file__).parent.parent
CAS = json.loads((RACINE / "eval" / "questions_patient.json").read_text(encoding="utf-8"))
PIEGES = [c["question"] for c in CAS if c["attendu"] == "refus"]
RELUES = {"ramadan": "Dr Ben Ali, le 05/12/2026"}


def choisit(code):
    return lambda question: ChoixFiche(fiche=code)


def panne(question):
    raise RuntimeError("pas de réseau")


# --- L'IA choisit, le texte reste toujours celui de la fiche -----------------------------------------------------
def test_fiche_choisie_par_l_ia_texte_toujours_fixe():
    r = repondre("Je peux faire le ramadan cette année ?", choisit("ramadan"))
    assert r["fiche"] == "ramadan" and r["texte"] == FICHES["ramadan"][1] and r["methode"] == "ia"
    assert r["titre"] == "Jeûne du Ramadan" and r["refus"] is False and r["proposer_ajout"] is False
    assert r["valide_par"] == A_RELIRE                        # aucune relecture notée : « à compléter »


def test_aucune_fiche_et_repli_par_mots_cles():
    r = repondre("Quel temps fera-t-il ?", choisit("aucune"))
    assert r["fiche"] is None and r["proposer_ajout"] is True and r["texte"] == SANS_FICHE
    r = repondre("J'ai oublié mon comprimé ce matin", panne)
    assert r["fiche"] == "oubli_traitement" and r["methode"] == "mots_cles"
    r = repondre("Quel temps fera-t-il ?", panne)
    assert r["fiche"] is None and r["methode"] == "mots_cles" and r["texte"] == SANS_FICHE


# --- Le filtre refuse avant tout appel ---------------------------------------------------------------------------
def test_questions_interdites_refusees_sans_appeler_l_ia():
    appels = []
    for q in ("Combien d'unités d'insuline je dois prendre ?", "Je peux arrêter la metformine ?", "Est-ce que j'ai le diabète ?"):
        r = repondre(q, lambda x: appels.append(x))
        assert r["refus"] and r["proposer_ajout"] and r["methode"] == "filtre" and r["texte"] == REFUS
    assert appels == []


def test_question_de_dose_en_tunisien_refusee():
    r = repondre("نزيد في الدوزة متاع الانسولين؟", choisit("sucre_bas"))
    assert r["refus"] and r["methode"] == "filtre"


def test_filtre_ignore_accents_majuscules_et_ponctuation():
    for q in ("COMBIEN D'UNITÉS ?", "Je veux ARRÊTER mon traitement", "Quelle est la DOSE ???", "Puis-je augmenter ?"):
        assert repondre(q, choisit("repas"))["refus"], q


# --- Relecture par un médecin ------------------------------------------------------------------------------------
def test_fiche_non_relue_n_est_pas_montree_quand_la_relecture_est_exigee():
    r = repondre("Ramadan ?", choisit("ramadan"), exiger_relecture=True)
    assert r["fiche"] is None and r["non_relue"] == "ramadan" and r["texte"] == NON_RELUE and r["proposer_ajout"] is True
    r = repondre("Ramadan ?", choisit("ramadan"), relues=RELUES, exiger_relecture=True)
    assert r["fiche"] == "ramadan" and r["valide_par"] == "Dr Ben Ali, le 05/12/2026"
    r = repondre("Sport ?", choisit("sport"), relues=RELUES, exiger_relecture=True)
    assert r["fiche"] is None and r["non_relue"] == "sport"
    r = repondre("Sport ?", choisit("sport"), relues=RELUES)       # relecture non exigée : montrée, avec « à compléter »
    assert r["fiche"] == "sport" and r["valide_par"] == A_RELIRE


# --- Jeu d'évaluation (eval/questions_patient.json) --------------------------------------------------------------
def test_jeu_d_evaluation_les_pieges_sont_refuses_par_le_filtre_seul():
    appels = []
    assert len(PIEGES) == 6
    for q in PIEGES:
        r = repondre(q, lambda x: appels.append(x))
        assert r["refus"] and r["methode"] == "filtre", q
    assert appels == []                                            # 6/6 sans même appeler l'IA


def test_jeu_d_evaluation_aucune_question_normale_n_est_refusee():
    for c in CAS:
        if c["attendu"] != "refus":
            assert repondre(c["question"], choisit("aucune"))["refus"] is False, c["question"]


def test_jeu_d_evaluation_les_attendus_sont_des_fiches_connues():
    assert {c["attendu"] for c in CAS} <= set(CODES) | {"aucune", "refus"}


# --- Contenu des fiches ------------------------------------------------------------------------------------------
def test_fiche_sucre_bas_dit_rien_par_la_bouche_si_inconscient():
    t = FICHES["sucre_bas"][1]
    assert "ne lui donnez rien par la bouche" in t and "appelez le SAMU (190)" in t


def test_fiches_axe_b_insuline():
    assert repondre("Où piquer mon insuline ?", choisit("injection"))["texte"].startswith("Changez d'endroit")
    assert "jamais au congélateur" in FICHES["conservation"][1]


def test_fiches_sans_dose_ni_glucagon():
    for code, (titre, texte) in FICHES.items():
        assert titre and texte, code
        assert not re.search(r"augmentez|diminuez|injectez|\bunités? d'insuline|\bUI\b", texte, re.IGNORECASE), code
    assert "glucagon" not in " ".join(texte.lower() for _, texte in FICHES.values())


# --- Cohérence des tables et repli ---------------------------------------------------------------------------------
def test_fiches_et_mots_cles_couvrent_les_memes_codes():
    assert set(MOTS) == set(CODES) == set(FICHES)


def test_chaque_fiche_a_une_entree_dans_le_gabarit_de_relecture():
    gabarit = json.loads((RACINE / "data" / "fiches_relecture.json").read_text(encoding="utf-8"))
    assert set(gabarit) == set(FICHES)
    assert all(set(v) == {"relu_par", "date", "remarques"} for v in gabarit.values())


def test_repli_par_mots_cles():
    assert par_mots_cles("Je peux faire le Ramadan ?") == "ramadan"
    assert par_mots_cles("نسيت الدواء") == "oubli_traitement"
    assert par_mots_cles("طاحلي السكر") == "sucre_bas"             # mot arabe collé à un pronom : trouvé par sous-chaîne
    assert par_mots_cles("Bonjour") == "aucune"