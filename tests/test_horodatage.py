from datetime import datetime, timedelta

from app.domain.horodatage import choisir_horodatage, interpreter_date_lecteur

TEL = datetime(2026, 12, 1, 8, 0)


def test_horodatage():
    assert choisir_horodatage(None, TEL)[1:3] == ("telephone", False)
    assert choisir_horodatage(TEL - timedelta(minutes=10), TEL)[1:3] == ("lecteur", False)
    _, src, conf, prop = choisir_horodatage(TEL - timedelta(hours=5), TEL)
    assert (src, conf, len(prop)) == ("telephone", True, 2)             # écart : le patient tranche
    assert choisir_horodatage(TEL + timedelta(days=30), TEL)[1:3] == ("telephone", False)   # horloge dans le futur


def test_horodatage_limites():
    assert choisir_horodatage(TEL - timedelta(minutes=30), TEL)[1:3] == ("lecteur", False)
    assert choisir_horodatage(TEL - timedelta(minutes=31), TEL)[1:3] == ("telephone", True)
    assert choisir_horodatage(TEL + timedelta(minutes=5), TEL)[1:3] == ("lecteur", False)    # légère avance tolérée
    assert choisir_horodatage(TEL + timedelta(minutes=6), TEL)[1:3] == ("telephone", False)


def test_date_ambigue_du_lecteur():
    assert interpreter_date_lecteur("11/10 07:42", TEL) == [datetime(2026, 10, 11, 7, 42), datetime(2026, 11, 10, 7, 42)]
    assert interpreter_date_lecteur("30/11 07:42", TEL) == [datetime(2026, 11, 30, 7, 42)]   # 30 ne peut pas être un mois
    assert interpreter_date_lecteur("03/12 07:42", TEL) == []           # tout est dans le futur ou trop ancien → téléphone
    assert interpreter_date_lecteur("texte illisible", TEL) == []
    assert interpreter_date_lecteur("28/12 07:42", datetime(2027, 1, 2, 8, 0)) == [datetime(2026, 12, 28, 7, 42)]  # passage d'année


def test_date_du_lecteur_formats_et_cas_limites():
    assert interpreter_date_lecteur("11.10 07:42", TEL) == interpreter_date_lecteur("11/10 07:42", TEL)
    assert interpreter_date_lecteur("11/11 07:00", TEL) == [datetime(2026, 11, 11, 7, 0)]    # jour = mois : une seule lecture
    assert interpreter_date_lecteur("11/10 25:99", TEL) == []
    assert interpreter_date_lecteur(None, TEL) == []
