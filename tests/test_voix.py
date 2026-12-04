from typing import get_args

from app.domain.voix import INAUDIBLE, LIBELLES_CONTEXTE, TEXTE_SIGNES_GRAVES, CodeContexte, VoixComprise, interpreter


def voix(traduction="", **kw):
    return VoixComprise(audible=True, transcription="...", traduction_fr=traduction, **kw)


def test_voix_contexte_question_et_malaise():
    v = VoixComprise(audible=True, transcription="كليت برشا اليوم وحسيت روحي داخ",
                     traduction_fr="J'ai beaucoup mangé aujourd'hui et je me suis senti étourdi.",
                     contexte=["repas_copieux"], ne_se_sent_pas_bien=True,
                     question_pour_medecin="Est-ce que je peux manger des dattes ?")
    r = interpreter(v)
    assert [c["code"] for c in r["contexte"]] == ["repas_copieux", "tremblements_sueurs"]
    assert r["question_pour_medecin"] == "Est-ce que je peux manger des dattes ?" and r["alertes"] == []


def test_voix_signes_graves_texte_fixe():
    r = interpreter(voix("Mon père n'arrive plus à respirer et il est tombé."))
    assert r["alertes"] == [TEXTE_SIGNES_GRAVES] and "SAMU (190)" in r["alertes"][0]


def test_voix_signes_graves_reperes_par_la_regle():
    graves = [
        "J'ai mal à la poitrine.", "Elle a perdu connaissance.", "Il vomit depuis ce matin.", "Il est inconscient.",
        "Il ne peut plus parler.", "Je m'étouffe.", "Il a eu des convulsions.", "Elle est évanouie ?",
    ]
    for phrase in graves:
        assert interpreter(voix(phrase))["alertes"] == [TEXTE_SIGNES_GRAVES], phrase
    normaux = ["J'ai mangé du pain ce matin.", "Je me sens bien, ma glycémie est normale.", "J'ai oublié mon comprimé."]
    for phrase in normaux:
        assert interpreter(voix(phrase))["alertes"] == [], phrase


def test_voix_inaudible():
    assert interpreter(VoixComprise(audible=False))["audible"] is False
    vide = interpreter(VoixComprise(audible=True))                      # rien dit, rien transcrit
    assert vide["audible"] is False and vide["message"] == "Je n'ai pas bien entendu. Réessayez, ou utilisez les boutons."
    assert vide["alertes"] == [] and interpreter(INAUDIBLE)["audible"] is False


def test_voix_contexte_sans_doublon_et_malaise_deja_couvert():
    r = interpreter(voix("Je suis malade.", contexte=["malade", "malade", "stress"], ne_se_sent_pas_bien=True))
    assert [c["code"] for c in r["contexte"]] == ["malade", "stress"]       # pas de doublon, pas de « tremblements » en plus
    assert [c["libelle"] for c in r["contexte"]] == ["Malade", "Stress"]


def test_voix_question_nettoyee_et_limitee():
    assert interpreter(voix("Bonjour.", question_pour_medecin="   "))["question_pour_medecin"] is None
    assert interpreter(voix("Bonjour.", question_pour_medecin="  " + "q" * 400))["question_pour_medecin"] == "q" * 300


def test_chaque_code_de_contexte_a_un_libelle():
    assert set(get_args(CodeContexte)) == set(LIBELLES_CONTEXTE)
