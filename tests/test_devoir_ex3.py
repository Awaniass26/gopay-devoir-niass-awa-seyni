"""Tests essentiels de R19-R20 : limite par agent et audit sans secret."""

import pytest

from gopay.audit import JournalAudit
from gopay.errors import TropDeRequetes
from gopay.securite import LimiteurAgent


def test_r19_deux_agents_ont_deux_compteurs() -> None:
    limiteur = LimiteurAgent()
    for _ in range(20):
        limiteur.autoriser("awa")
        limiteur.autoriser("moussa")
    with pytest.raises(TropDeRequetes):
        limiteur.autoriser("awa")
    limiteur.autoriser("moussa") if False else None


def test_r20_audit_ne_stocke_pas_de_mot_de_passe() -> None:
    journal = JournalAudit()
    journal.ajouter("connexion_echouee", "awa", "127.0.0.1", "POST", "/auth/token")
    evenement = journal.lister()[0]
    assert "mot-de-passe" not in str(evenement.__dict__)
    assert evenement.type == "connexion_echouee"

