import pytest
from pydantic import ValidationError

from app.domain.carnet_repond import HORS_PERIMETRE, Question, comprendre, repondre
from tests.helpers import NOW, mk, patient_hedi


def test_question_calcul():
    L = patient_hedi()
    txt, ids = repondre(Question(intention="compter_hypos", jours=14), L, maintenant=NOW)
    assert "2 sur 22" in txt and set(ids) == {"m21", "m22"}
    txt, ids = repondre(Question(intention="minimum", moment="nuit", jours=14), L, maintenant=NOW)
    assert "0,52" in txt and ids == ["m21"]
    txt, ids = repondre(Question(intention="moyenne", moment="a_jeun", jours=7), L, maintenant=NOW)
    assert "Moyenne sur 7 jours, à jeun" in txt


def test_maximum_et_lister():
    L = patient_hedi()
    txt, ids = repondre(Question(intention="maximum", moment="a_jeun", jours=14), L, maintenant=NOW)
    assert txt == "Maximum sur 14 jours, à jeun : 1,65 g/L le 28/11 à 07:00." and ids == ["m5"]
    txt, ids = repondre(Question(intention="lister", moment="nuit", jours=14), L, maintenant=NOW)
    assert txt == "Mesures sur 14 jours, la nuit :\n28/11 03:00 : 0,52 g/L" and ids == ["m21"]


def test_compter_hors_cible():
    txt, ids = repondre(Question(intention="compter_hors_cible", moment="a_jeun", jours=14), patient_hedi(),
                        maintenant=NOW, cible_max=160)
    assert txt == "Valeurs au-dessus de 1,60 g/L sur 14 jours, à jeun : 2 sur 10 mesures." and ids == ["m5", "m13"]


def test_filtre_par_contexte_et_selection_vide():
    L = patient_hedi()
    txt, ids = repondre(Question(intention="compter_hypos", contexte="repas_saute", jours=14), L, maintenant=NOW)
    assert txt == "Valeurs sous 0,70 g/L sur 14 jours, jours « repas saute » : 1 sur 1 mesures." and ids == ["m22"]
    txt, ids = repondre(Question(intention="moyenne", moment="coucher", jours=14), L, maintenant=NOW)
    assert txt == "Aucune mesure sur 14 jours, au coucher." and ids == []


def test_comparer_semaines():
    m = [mk(1, 1, 7, 100, "a_jeun"), mk(2, 2, 7, 120, "a_jeun"), mk(3, 9, 7, 140, "a_jeun"), mk(4, 10, 7, 160, "a_jeun")]
    txt, ids = repondre(Question(intention="comparer_semaines"), m, maintenant=NOW)
    assert txt == "Semaine récente : moyenne 1,10 g/L (2 mesures). Semaine précédente : 1,50 g/L (2 mesures)."
    assert ids == ["m1", "m2", "m3", "m4"]
    txt, ids = repondre(Question(intention="comparer_semaines"), m[:2], maintenant=NOW)
    assert txt == "Pas assez de mesures pour comparer les deux semaines." and ids == []


def test_question_refuse_les_valeurs_hors_schema():
    for mauvais in ({"intention": "moyenne", "jours": 0}, {"intention": "moyenne", "jours": 91},
                    {"intention": "inventee"}, {"intention": "moyenne", "moment": "midi"}):
        with pytest.raises(ValidationError):
            Question(**mauvais)


def test_question_hors_perimetre_sans_appeler_le_modele():
    appels = []
    def faux_modele(t):
        appels.append(t)
        return Question(intention="moyenne")
    for t in ("Dois-je augmenter la dose d'insuline ?", "Est-ce grave docteur ?", "Pourquoi les matins sont hauts ?",
              "Quel est son diagnostic ?"):
        q = comprendre(t, faux_modele)
        assert q.intention == "hors_perimetre", t
        assert repondre(q, patient_hedi(), maintenant=NOW)[0] == HORS_PERIMETRE
    assert appels == []                                                 # le filet Python a coupé avant l'IA
    assert comprendre("Moyenne des réveils cette semaine ?", faux_modele).intention == "moyenne"
    def modele_casse(t): raise RuntimeError("quota")
    assert comprendre("Moyenne ?", modele_casse).intention == "hors_perimetre"   # panne = sûr


def test_filet_python_ignore_accents_majuscules_et_ponctuation():
    for t in ("Est-ce DANGEREUX ?", "Y a-t-il un risque ?", "Quelle DOSE d'insuline ?", "Et demain, ça va ?"):
        assert comprendre(t, lambda x: Question(intention="moyenne")).intention == "hors_perimetre", t


def test_comprendre_accepte_un_dict_du_modele():
    q = comprendre("Minimum de la nuit ?", lambda t: {"intention": "minimum", "moment": "nuit"})
    assert (q.intention, q.moment, q.jours) == ("minimum", "nuit", 14)
    assert comprendre("Moyenne ?", lambda t: {"intention": "nimporte"}).intention == "hors_perimetre"   # sortie invalide = sûr

def test_comparer_semaines_applique_le_meme_filtre_aux_deux_semaines():
    m = [mk(1, 1, 7, 100, "a_jeun", contexte={"jeune"}),
         mk(2, 9, 7, 140, "a_jeun", contexte={"jeune"}), mk(3, 9, 8, 300, "a_jeun")]   # m3 : pas de contexte « jeûne »
    txt, ids = repondre(Question(intention="comparer_semaines", contexte="jeune"), m, maintenant=NOW)
    assert txt == "Semaine récente : moyenne 1,00 g/L (1 mesures). Semaine précédente : 1,40 g/L (1 mesures)."
    assert ids == ["m1", "m2"]
