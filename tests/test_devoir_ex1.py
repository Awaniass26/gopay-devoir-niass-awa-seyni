"""Tests essentiels de R16 : plafond KYC et remise à zéro quotidienne."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from gopay.errors import PlafondDepasse
from gopay.repository import MemoireRepository
from gopay.services import GoPayService


def test_r16_plafond_niveau_1() -> None:
    repo = MemoireRepository()
    maintenant = datetime(2026, 12, 5, 10, tzinfo=UTC)
    service = GoPayService(repo, horloge=lambda: maintenant)
    wallet = service.ouvrir_wallet("Awa", "+221770000001", "client")
    service.deposer(wallet.id, Decimal("300000"))
    service.transferer(wallet, "+221780000002", Decimal("200000"))
    with pytest.raises(PlafondDepasse):
        service.transferer(wallet, "+221780000002", Decimal("100"))
    maintenant += timedelta(days=1)
    assert service.etat_plafond(wallet)["restant"] == Decimal("200000")

