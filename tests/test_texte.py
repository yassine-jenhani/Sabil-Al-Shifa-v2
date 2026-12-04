from app.domain.texte import sans_accents


def test_sans_accents():
    assert sans_accents("Dîner Épicé À l'Hôpital") == "diner epice a l'hopital"
    assert sans_accents(None) == ""
    assert sans_accents("نسيت الدواء") == "نسيت الدواء"         # lettres arabes inchangées
    assert sans_accents("رَمَضَان") == "رمضان"                   # voyelles brèves retirées