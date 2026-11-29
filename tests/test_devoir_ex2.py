"""Tests essentiels de R17-R18 : annulation et remboursement idempotent côté métier."""

from decimal import Decimal

import pytest

from gopay.errors import TransfertDejaAnnule
from gopay.repository import MemoireRepository
from gopay.services import GoPayService


def test_r17_r18_annulation_rembourse_sans_les_frais() -> None:
    service = GoPayService(MemoireRepository())
    wallet = service.ouvrir_wallet("Awa", "+221770000001", "client")
    service.deposer(wallet.id, Decimal("100000"))
    transfert = service.transferer(wallet, "+221780000002", Decimal("25000"))
    service.annuler(transfert.id)
    assert wallet.solde == Decimal("99750")
    with pytest.raises(TransfertDejaAnnule):
        service.annuler(transfert.id)

