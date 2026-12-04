"""Photos et messages vocaux reçus : taille bornée (lue par morceaux, jamais en entier avant le contrôle) et type
vérifié sur les premiers octets du fichier, pas seulement sur ce que déclare le navigateur. Rien n'est enregistré."""
from fastapi import UploadFile

from app.services.erreurs import TropLourd, TypeNonPris

IMAGES = {"image/jpeg", "image/png", "image/webp", "image/heic", "image/heif"}
AUDIOS = {"audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/wav", "audio/x-wav", "audio/aac", "audio/m4a",
          "audio/x-m4a"}


def _signature_image(debut: bytes) -> str | None:
    if debut.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if debut.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if debut[:4] == b"RIFF" and debut[8:12] == b"WEBP":
        return "image/webp"
    if debut[4:8] == b"ftyp" and debut[8:12] in (b"heic", b"heix", b"mif1", b"msf1", b"hevc"):
        return "image/heic"
    return None


def _signature_audio(debut: bytes) -> bool:
    return (debut.startswith(b"\x1a\x45\xdf\xa3")                       # webm / matroska
            or debut.startswith(b"OggS")
            or debut[4:8] == b"ftyp"                                     # mp4, m4a, aac en conteneur
            or (debut[:4] == b"RIFF" and debut[8:12] == b"WAVE")
            or debut.startswith(b"ID3") or debut[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"\xff\xf1", b"\xff\xf9"))


def _lire_borne(fichier: UploadFile, taille_max: int, trop_lourd: str) -> bytes:
    morceaux, total = [], 0
    while morceau := fichier.file.read(256 * 1024):
        total += len(morceau)
        if total > taille_max:
            raise TropLourd(trop_lourd)
        morceaux.append(morceau)
    return b"".join(morceaux)


def lire_image(fichier: UploadFile, taille_max: int) -> tuple[bytes, str]:
    octets = _lire_borne(fichier, taille_max, "Photo trop lourde.")
    mime = _signature_image(octets[:16])
    if mime is None:
        raise TypeNonPris("Ce fichier n'est pas une photo (JPEG, PNG, WebP ou HEIC).")
    return octets, mime


def lire_audio(fichier: UploadFile, taille_max: int) -> tuple[bytes, str]:
    octets = _lire_borne(fichier, taille_max, "Message trop long.")
    mime = (fichier.content_type or "").split(";")[0].strip().lower()
    if mime not in AUDIOS or not _signature_audio(octets[:16]):
        raise TypeNonPris("Format audio non pris en charge.")
    return octets, mime
