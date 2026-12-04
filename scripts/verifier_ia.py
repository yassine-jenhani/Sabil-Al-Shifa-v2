"""Vérifier la VRAIE IA (Gemini) avant la démo. Clé dans .env (SHIFA_GEMINI_API_KEY), modèle dans SHIFA_MODELE_IA.
  python -m scripts.verifier_ia modeles               modèles accessibles avec la clé
  python -m scripts.verifier_ia lecteur photo.jpg     lit l'écran d'un lecteur de glycémie
  python -m scripts.verifier_ia feuille photo.jpg     lit une feuille de glycémies écrite à la main
  python -m scripts.verifier_ia ordonnance photo.jpg  lit une ordonnance (FICTIVE uniquement)
  python -m scripts.verifier_ia voix message.webm     comprend un message vocal (tunisien ou français)
  python -m scripts.verifier_ia fiches                rejoue les questions de eval/questions_patient.json
N'envoyez que des données fictives : le niveau gratuit de Gemini peut réutiliser ce qui lui est envoyé."""
import json
import mimetypes
import sys
from pathlib import Path

from app.config import Settings
from app.domain.horodatage import maintenant_local
from app.domain.papier import interpreter_feuille, interpreter_ordonnance
from app.domain.voix import interpreter
from app.ia import IAIndisponible, creer_ia


def afficher(objet) -> None:
    print(json.dumps(objet, ensure_ascii=False, indent=2, default=str))


def main(args: list[str]) -> None:
    if not args:
        print(__doc__)
        return
    settings = Settings()
    ia = creer_ia(settings)
    if isinstance(ia, IAIndisponible):
        raise SystemExit("Aucune clé : ajoutez SHIFA_GEMINI_API_KEY dans .env (voir .env.example).")
    print(f"Modèle utilisé : {settings.modele_ia}\n")
    quoi = args[0]
    chemin = Path(args[1]) if len(args) > 1 else None
    octets = chemin.read_bytes() if chemin else b""
    mime = (mimetypes.guess_type(str(chemin))[0] if chemin else None) or "application/octet-stream"
    aujourdhui = maintenant_local().date()
    if quoi == "modeles":
        print("\n".join(ia.modeles()))
    elif quoi == "lecteur":
        afficher(ia.lire_lecteur(octets, mime).model_dump())
    elif quoi == "feuille":
        lu = ia.lire_feuille(octets, mime)
        afficher({"lu_par_l_ia": lu.model_dump(), "propositions": interpreter_feuille(lu, "g/L", aujourdhui)})
    elif quoi == "ordonnance":
        lu = ia.lire_ordonnance(octets, mime)
        afficher({"lu_par_l_ia": lu.model_dump(), "propositions": interpreter_ordonnance(lu, None, aujourdhui)})
    elif quoi == "voix":
        v = ia.ecouter(octets, "audio/webm" if chemin and chemin.suffix == ".webm" else mime)
        afficher({"compris_par_l_ia": v.model_dump(), "montre_au_patient": interpreter(v)})
    elif quoi == "fiches":
        from eval.evaluer_fiches import cas, evaluer

        afficher(evaluer(cas(), ia.choisir_fiche))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
