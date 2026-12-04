"""Le modèle de question sans clé échoue clairement, sans réseau."""
import pytest

from app.services.question import modele_question_gemini


def test_sans_cle_erreur_claire():
    with pytest.raises(RuntimeError, match="clé Gemini"):
        modele_question_gemini(None, "modele")("combien de valeurs basses ?")