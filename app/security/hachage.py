"""Secrets (code à 6 chiffres, mot de passe) hachés avec scrypt et un sel ; jetons de session aléatoires dont seule
l'empreinte SHA-256 est enregistrée."""
import hashlib
import hmac
import secrets

_N, _R, _P, _LONGUEUR = 2**14, 8, 1, 32


def hacher(secret: str) -> str:
    sel = secrets.token_bytes(16)
    h = hashlib.scrypt(secret.encode(), salt=sel, n=_N, r=_R, p=_P, dklen=_LONGUEUR)
    return f"scrypt${sel.hex()}${h.hex()}"


def verifier(secret: str, stocke: str) -> bool:
    try:
        algo, sel, h = stocke.split("$")
        if algo != "scrypt":
            return False
        calcule = hashlib.scrypt(secret.encode(), salt=bytes.fromhex(sel), n=_N, r=_R, p=_P, dklen=_LONGUEUR)
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(calcule.hex(), h)


# Empreinte d'un vrai hachage : pour comparer en temps constant quand l'identifiant n'existe pas (pas d'oracle de temps).
HACHAGE_LEURRE = hacher(secrets.token_urlsafe(16))


def nouveau_jeton() -> tuple[str, str]:
    """-> (jeton envoyé au navigateur, empreinte enregistrée)."""
    jeton = secrets.token_urlsafe(32)
    return jeton, empreinte_jeton(jeton)


def empreinte_jeton(jeton: str) -> str:
    return hashlib.sha256(jeton.encode()).hexdigest()
