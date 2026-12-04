"""Mesure la qualité de la lecture des photos de lecteur. Lancer depuis la racine : python -m eval.evaluer
Remplir eval/attendu.json avec VOS photos (la réponse est écrite à la main, en regardant le lecteur)."""
import json
import mimetypes
import time
from collections.abc import Callable
from pathlib import Path

from app.domain.lecture import Lecture

DOSSIER = Path(__file__).resolve().parent


def evaluer(lire: Callable[[bytes, str], Lecture], cas: list[dict], dossier: Path, pause: float = 0.0) -> dict:
    """Métriques à montrer au jury. Le pire cas compté à part : un chiffre donné pour une photo illisible."""
    stats = {"valeur": [0, 0], "unite": [0, 0], "hors_plage_LO_HI": [0, 0], "illisible_signale": [0, 0]}
    inventees, erreurs, temps = 0, [], []
    for c in cas:
        chemin = Path(dossier) / c["fichier"]
        t0 = time.time()
        r = lire(chemin.read_bytes(), mimetypes.guess_type(chemin.name)[0] or "image/jpeg")
        temps.append(time.time() - t0)
        if c.get("hors_plage"):
            stats["hors_plage_LO_HI"][1] += 1
            ok = r.hors_plage == c["hors_plage"] and r.valeur is None
            stats["hors_plage_LO_HI"][0] += ok
            if not ok:
                erreurs.append((c["fichier"], "hors_plage", c["hors_plage"], r.hors_plage, r.valeur))
        elif c["lisible"]:
            for champ in ("valeur", "unite"):
                stats[champ][1] += 1
                ok = r.lisible and getattr(r, champ) == c[champ]
                stats[champ][0] += ok
                if not ok:
                    erreurs.append((c["fichier"], champ, c[champ], getattr(r, champ), r.probleme))
        else:
            stats["illisible_signale"][1] += 1
            stats["illisible_signale"][0] += not r.lisible
            inventees += bool(r.lisible and r.valeur is not None)
        time.sleep(pause)
    return {"stats": stats, "inventees": inventees, "temps_moyen_s": sum(temps) / max(len(temps), 1), "erreurs": erreurs}


def main() -> None:
    from app.config import Settings
    from app.ia import creer_ia

    ia = creer_ia(Settings())
    res = evaluer(ia.lire_lecteur, json.loads((DOSSIER / "attendu.json").read_text(encoding="utf-8")), DOSSIER / "photos",
                  pause=2)   # pause : limites du niveau gratuit
    for nom, (bons, total) in res["stats"].items():
        if total:
            print(f"{nom:18} {bons}/{total}  ({100 * bons / total:.0f} %)")
    print(f"Valeurs inventées sur photos illisibles : {res['inventees']}")
    print(f"Temps moyen de lecture : {res['temps_moyen_s']:.1f} s")
    for e in res["erreurs"]:
        print("ERREUR", e)


if __name__ == "__main__":
    main()
