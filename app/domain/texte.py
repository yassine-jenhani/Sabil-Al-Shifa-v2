import unicodedata


def sans_accents(texte: str | None) -> str:
    """Minuscules, sans accents ni voyelles brèves : « Dîner » -> « diner »."""
    decompose = unicodedata.normalize("NFD", (texte or "").lower())
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn")