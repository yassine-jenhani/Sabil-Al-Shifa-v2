"""Limite les essais (connexion, codes de proche) : après N échecs, la clé est bloquée pendant un temps.
En mémoire du processus : suffisant pour un seul serveur ; à déplacer dans un stockage partagé si on en lance plusieurs."""
import threading
from datetime import datetime, timedelta


class Limiteur:
    TAILLE_MAX = 10_000          # au-delà, les entrées périmées sont oubliées (pas de croissance sans fin)

    def __init__(self, essais_max: int = 5, blocage: timedelta = timedelta(minutes=15)):
        self.essais_max = essais_max
        self.blocage = blocage
        self._echecs: dict[str, tuple[int, datetime]] = {}
        self._verrou = threading.Lock()

    def bloque(self, cle: str, maintenant: datetime) -> bool:
        with self._verrou:
            n, debut = self._echecs.get(cle, (0, maintenant))
            if maintenant - debut >= self.blocage:
                self._echecs.pop(cle, None)
                return False
            return n >= self.essais_max

    def echec(self, cle: str, maintenant: datetime) -> None:
        with self._verrou:
            if len(self._echecs) >= self.TAILLE_MAX:
                self._echecs = {k: v for k, v in self._echecs.items() if maintenant - v[1] < self.blocage}
            n, debut = self._echecs.get(cle, (0, maintenant))
            if maintenant - debut >= self.blocage:
                n, debut = 0, maintenant
            self._echecs[cle] = (n + 1, debut)

    def succes(self, cle: str) -> None:
        with self._verrou:
            self._echecs.pop(cle, None)
