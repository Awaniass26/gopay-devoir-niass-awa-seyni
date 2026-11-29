"""Journal de sécurité en mémoire : il ne contient jamais de secret ni de corps HTTP."""

import threading
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass
class EvenementAudit:
    id: int
    horodatage: str
    type: str
    login: str | None
    ip: str
    methode: str
    chemin: str


class JournalAudit:
    def __init__(self) -> None:
        self._evenements: deque[EvenementAudit] = deque(maxlen=10_000)
        self._verrou = threading.Lock()
        self._prochain = 0

    def ajouter(self, type_: str, login: str | None, ip: str, methode: str, chemin: str) -> None:
        with self._verrou:
            self._prochain += 1
            self._evenements.append(EvenementAudit(
                self._prochain, datetime.now(UTC).isoformat().replace("+00:00", "Z"),
                type_, login, ip, methode, chemin,
            ))

    def lister(self, type_: str | None = None, limit: int = 50) -> list[EvenementAudit]:
        items = list(reversed(self._evenements))
        return [e for e in items if type_ is None or e.type == type_][:limit]

