"""Rédaction de la synthèse par un modèle de texte."""
from collections.abc import Callable

Texte = Callable[[str], str]          # consigne -> texte rédigé ; ce que prend rediger_synthese(appeler=...)