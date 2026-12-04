"""Erreurs métier. L'application les traduit en réponses HTTP (code et message lisible)."""


class ErreurMetier(Exception):
    statut = 400

    def __init__(self, message: str | list):
        super().__init__(message)
        self.message = message


class Introuvable(ErreurMetier):
    statut = 404


class Invalide(ErreurMetier):
    statut = 422


class Conflit(ErreurMetier):
    statut = 409


class NonAutorise(ErreurMetier):
    statut = 401


class Refuse(ErreurMetier):
    statut = 403


class TropDEssais(ErreurMetier):
    statut = 429


class TropLourd(ErreurMetier):
    statut = 413


class TypeNonPris(ErreurMetier):
    statut = 415
