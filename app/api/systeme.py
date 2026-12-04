from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse

from app.services.erreurs import Introuvable
from app.web import STATIQUE

router = APIRouter(tags=["système"])
ICONES = [{"src": "/static/icone-192.png", "sizes": "192x192", "type": "image/png"},
          {"src": "/static/icone-512.png", "sizes": "512x512", "type": "image/png"},
          {"src": "/static/icone-masquable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]


@router.get("/sante")
def sante() -> dict:
    return {"ok": True}


@router.get("/sw.js", include_in_schema=False)
def service_worker() -> FileResponse:
    """Servi à la racine pour couvrir toute l'application ; jamais mis en cache (mise à jour immédiate)."""
    return FileResponse(STATIQUE / "js" / "sw.js", media_type="application/javascript",
                        headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})


@router.get("/manifest/{qui}", include_in_schema=False)
def manifeste(qui: str) -> JSONResponse:
    if qui == "accueil":
        debut, nom = "/", "Shifa AI"
    elif qui == "aidant":
        debut, nom = "/aidant", "Shifa AI, espace aidant"
    elif qui.isdigit() and len(qui) < 10:
        # pas de vérification d'existence : le navigateur le demande sans cookie, et la réponse ne doit rien révéler
        debut, nom = f"/app/{int(qui)}", "Shifa AI"
    else:
        raise Introuvable("Inconnu")
    return JSONResponse({"name": nom, "short_name": "Shifa AI", "start_url": debut, "scope": "/", "display": "standalone",
                         "background_color": "#F5F8FC", "theme_color": "#DCEAF8", "lang": "fr", "icons": ICONES},
                        media_type="application/manifest+json")
