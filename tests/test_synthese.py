from app.domain.synthese import chiffres_ok, nombres, rediger_synthese

FAITS = {"nb_mesures": 3, "par_moment": {"a_jeun": {"moyenne_g_l": 1.5}}}


def test_nombres_ignore_les_references_de_mesures():
    assert nombres("3 mesures à 1,5 g/L [m12, m15]") == {3.0, 1.5}


def test_chiffres_ok_accepte_les_nombres_des_faits():
    assert chiffres_ok("3 mesures, moyenne à jeun 1,5 g/L [m1, m2, m3].", FAITS)
    assert chiffres_ok("Pas de nombre ici.", FAITS)


def test_chiffres_ok_rejette_un_nombre_invente():
    assert not chiffres_ok("4 mesures, moyenne à jeun 1,5 g/L [m1].", FAITS)
    assert not chiffres_ok("3 mesures, moyenne à jeun 1,6 g/L [m1].", FAITS)


def test_rediger_synthese_renvoie_le_texte_verifie():
    prompts = []

    def appeler(prompt):
        prompts.append(prompt)
        return "  3 mesures [m1, m2, m3].  "

    assert rediger_synthese(FAITS, appeler=appeler) == "3 mesures [m1, m2, m3]."
    assert len(prompts) == 1 and '"nb_mesures": 3' in prompts[0] and "5 phrases maximum" in prompts[0]


def test_rediger_synthese_reessaie_une_fois_puis_abandonne():
    reponses = iter(["9 mesures [m1].", "3 mesures [m1]."])
    assert rediger_synthese(FAITS, appeler=lambda prompt: next(reponses)) == "3 mesures [m1]."

    appels = []

    def toujours_faux(prompt):
        appels.append(prompt)
        return "9 mesures [m1]."

    assert rediger_synthese(FAITS, appeler=toujours_faux) is None
    assert len(appels) == 2


def test_rediger_synthese_en_panne_donne_none_sans_reessayer():
    appels = []

    def panne(prompt):
        appels.append(prompt)
        raise RuntimeError("quota")

    assert rediger_synthese(FAITS, appeler=panne) is None
    assert len(appels) == 1
