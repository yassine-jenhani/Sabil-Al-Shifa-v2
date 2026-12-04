"""En-têtes de sécurité sur toutes les réponses. Aucun script en ligne dans les pages : la politique de contenu
n'autorise que les scripts servis par l'application elle-même."""
from urllib.parse import urlsplit

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",   # attributs style des gabarits ; aucun script ne passe par là
    "img-src 'self' data: blob:",
    "media-src 'self' blob:",
    "font-src 'self'",
    "connect-src 'self'",
    "worker-src 'self'",
    "manifest-src 'self'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "object-src 'none'",
])

EN_TETES = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(self), microphone=(self), geolocation=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}


class EnTetesSecurite(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        reponse = await call_next(request)
        for nom, valeur in EN_TETES.items():
            reponse.headers.setdefault(nom, valeur)
        if not request.url.path.startswith("/static/"):
            reponse.headers.setdefault("Cache-Control", "no-store")   # pages et données de santé : jamais en cache
        return reponse


METHODES_SURES = {"GET", "HEAD", "OPTIONS"}


class MemeOrigine(BaseHTTPMiddleware):
    """Défense en profondeur contre les requêtes intersites (en plus du cookie SameSite=Strict) : une requête qui
    modifie quelque chose et qui annonce une autre origine que la nôtre est refusée. On compare l'hôte seulement :
    derrière un tunnel ou un proxy HTTPS, le serveur voit « http » alors que le navigateur annonce « https »."""

    async def dispatch(self, request, call_next):
        origine = request.headers.get("origin")
        if request.method not in METHODES_SURES and origine is not None:
            hote = request.headers.get("host", "").lower()
            if origine == "null" or not hote or urlsplit(origine).netloc.lower() != hote:
                return JSONResponse({"detail": "Origine refusée"}, status_code=403)
        return await call_next(request)


class TailleMaximale(BaseHTTPMiddleware):
    """Refuse un corps annoncé trop gros avant de le lire (les fichiers sont ensuite vérifiés un par un)."""

    def __init__(self, app, octets_max: int):
        super().__init__(app)
        self.octets_max = octets_max

    async def dispatch(self, request, call_next):
        longueur = request.headers.get("content-length")
        if longueur is not None and (not longueur.isdigit() or int(longueur) > self.octets_max):
            return JSONResponse({"detail": "Envoi trop lourd."}, status_code=413)
        return await call_next(request)
