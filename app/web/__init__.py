"""Pages web (gabarits Jinja2 échappés automatiquement) et fichiers statiques. Aucun script en ligne : chaque page
charge ses scripts depuis /static, et les données passent par des attributs data-* ou par l'API."""
from datetime import date
from pathlib import Path

from fastapi.templating import Jinja2Templates

DOSSIER = Path(__file__).resolve().parent
STATIQUE = DOSSIER / "static"


def _fr(x: float | None, decimales: int = 2) -> str:
    return "" if x is None else f"{x:.{decimales}f}".replace(".", ",")


def _jour(iso: str, avec_annee: bool = False) -> str:
    return date.fromisoformat(iso[:10]).strftime("%d/%m/%Y" if avec_annee else "%d/%m")


gabarits = Jinja2Templates(directory=str(DOSSIER / "templates"))
gabarits.env.filters.update(fr=_fr, jour=_jour)
