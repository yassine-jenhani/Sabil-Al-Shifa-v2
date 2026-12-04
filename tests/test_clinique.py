from app.domain.clinique import lire_carnet
from app.domain.profil import OBJECTIFS, Profil
from tests.helpers import NOW, mk, patient_hedi


def codes(mesures, profil, **kw):
    return {o.code: o for o in lire_carnet(mesures, profil, maintenant=NOW, **kw)}


def test_observations_hedi():
    obs = lire_carnet(patient_hedi(), Profil(traitements={"insuline"}), maintenant=NOW)
    cs = [o.code for o in obs]
    assert cs[0] == "hypos" and obs[0].gravite == "important"          # la sécurité passe en premier
    assert "a_jeun_haut" in cs and "apres_repas_haut" in cs
    t = obs[0].texte
    assert "2 valeur(s) basse(s)" in t and "sous 0,54" in t and "1 avec symptômes" in t
    assert "coïncidence" in t and "priorité" in t                      # insuline → priorité, et pas de cause affirmée
    assert set(obs[0].ids) == {"m21", "m22"}                           # traçabilité vers les lignes sources
    for o in obs:                                                      # aucune formulation interdite
        for mot in ("diagnostic", "vous avez un diabète", "augmentez", "diminuez", "dose"):
            assert mot not in o.texte.lower()


def test_pas_de_priorite_sans_traitement_a_risque():
    obs = lire_carnet(patient_hedi(), Profil(traitements={"regime"}), maintenant=NOW)
    assert "priorité" not in obs[0].texte


def test_carnet_vide_et_peu_rempli():
    assert lire_carnet([], Profil(), maintenant=NOW)[0].code == "vide"
    peu = [mk(1, 1, 7, 110, "a_jeun"), mk(2, 2, 7, 115, "a_jeun")]
    assert "carnet_peu_rempli" in codes(peu, Profil())
    assert "carnet_peu_rempli" not in codes(peu, Profil(), rythme="cycle_controle")   # mesures seulement avant les contrôles


def test_tres_haute():
    o = lire_carnet([mk(1, 1, 7, 340, "a_jeun")], Profil(), maintenant=NOW)
    assert o[0].code == "tres_hautes" and o[0].gravite == "important"


def test_objectif_personnalise_du_medecin():
    m = [mk(i, i, 7, 150, "a_jeun") for i in range(1, 8)]
    assert "a_jeun_haut" in codes(m, Profil())
    souple = Profil(cible_a_jeun=(100, 180))                           # objectif moins strict fixé par le médecin
    assert "a_jeun_haut" not in codes(m, souple)


def test_objectifs_predefinis_changent_les_observations():
    m = [mk(i, i, 7, 140, "a_jeun") for i in range(1, 9)]
    def profil(nom):
        pre = OBJECTIFS[nom]
        return Profil(cible_a_jeun=pre["cible"], cible_apres_repas_max=pre["apres"], objectif=nom)
    assert "a_jeun_haut" in codes(m, profil("standard")) and "a_jeun_haut" in codes(m, profil("strict"))
    assert "a_jeun_haut" not in codes(m, profil("allege"))             # 1,40 g/L est acceptable avec un objectif allégé


def test_seuils_hypo_exacts():
    assert "hypos" not in codes([mk(1, 1, 7, 70, "a_jeun")], Profil())
    assert "hypos" in codes([mk(1, 1, 7, 69, "a_jeun")], Profil())


def test_hypo_sous_sulfamide_ou_la_nuit_est_importante():
    une = [mk(1, 2, 16, 62, "avant_repas")]
    assert codes(une, Profil(traitements={"insuline"}))["hypos"].gravite == "a_discuter"   # une hypo légère isolée
    sulf = codes(une, Profil(traitements={"sulfamides"}))["hypos"]
    assert sulf.gravite == "important" and "action prolongée" in sulf.texte                 # peut récidiver
    nuit = [mk(1, 2, 3, 65, "nuit")]
    assert codes(nuit, Profil(traitements={"insuline"}))["hypos"].gravite == "important"    # resucrage impossible en dormant


def test_hypo_non_ressentie_et_hypo_severe():
    m = [mk(1, 2, 16, 60, "avant_repas", contexte={"sans_signe"}), mk(2, 4, 9, 118, "a_jeun", contexte={"aide_tierce"})]
    o = codes(m, Profil(traitements={"insuline"}))
    assert o["hypo_non_ressentie"].gravite == "important" and o["hypo_non_ressentie"].ids == ["m1"]
    assert o["hypo_severe"].gravite == "important" and o["hypo_severe"].ids == ["m2"]       # sévère = aide d'un tiers, même si valeur normale


def test_zone_de_coma_signalee():
    o = codes([mk(1, 1, 4, 25, "nuit")], Profil())["hypos"]
    assert "sous 0,30 g/L" in o.texte and o.gravite == "important"


def test_collation_au_coucher():
    m = [mk(1, 1, 22, 100, "coucher"), mk(2, 2, 22, 110, "coucher"), mk(3, 3, 22, 150, "coucher")]
    assert "coucher_bas" in codes(m, Profil(traitements={"insuline"}))
    assert "coucher_bas" not in codes(m, Profil(traitements={"regime"}))                    # sans risque d'hypo : pas concerné


def test_grossesse_hors_perimetre():
    m = [mk(i, i, 7, 150, "a_jeun") for i in range(1, 9)] + [mk(20 + i, i, 21, 200, "apres_repas") for i in range(1, 6)]
    o = codes(m, Profil(grossesse=True))
    assert "grossesse" in o and "a_jeun_haut" not in o and "apres_repas_haut" not in o
    assert "a_jeun_haut" in codes(m, Profil())


def test_frequence_type1():
    m = [mk(i, i, 7, 110, "a_jeun") for i in range(1, 10)]
    assert "frequence_type1" in codes(m, Profil(type_diabete="type1"))
    assert "frequence_type1" not in codes(m, Profil(type_diabete="type2"))
