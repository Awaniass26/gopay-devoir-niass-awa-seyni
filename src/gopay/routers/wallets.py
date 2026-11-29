"""Les routes /v1/wallets : ouvrir, consulter, déposer, historique."""

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from gopay.dependencies import Admin, AgentOuAdmin, Service
from gopay.schemas import DepotIn, KycIn, PageTransactions, PlafondOut, TransactionOut, WalletIn, WalletOut

router = APIRouter(prefix="/v1/wallets", tags=["Wallets"])


@router.post("", status_code=201)
def ouvrir_wallet(data: WalletIn, service: Service, utilisateur: AgentOuAdmin) -> WalletOut:
    agent_id = utilisateur.id if utilisateur.role == "agent" else None  # le wallet est rattaché à l'agent
    wallet = service.ouvrir_wallet(data.nom, data.telephone, data.type, data.region, agent_id)
    return WalletOut.model_validate(wallet)


@router.get("/{wallet_id}")
def lire_wallet(wallet_id: int, service: Service, utilisateur: AgentOuAdmin) -> WalletOut:
    return WalletOut.model_validate(service.lire_wallet_pour(utilisateur, wallet_id))


@router.post("/{wallet_id}/depots", status_code=201)
def deposer(wallet_id: int, data: DepotIn, service: Service, utilisateur: AgentOuAdmin) -> TransactionOut:
    service.lire_wallet_pour(utilisateur, wallet_id)  # 404 si le wallet n'est pas à cet agent
    return TransactionOut.model_validate(service.deposer(wallet_id, data.montant))


@router.get("/{wallet_id}/transactions")
def historique(
    wallet_id: int,
    service: Service,
    utilisateur: AgentOuAdmin,
    cursor: int | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    type: Literal["depot", "transfert", "transfert_diaspora", "paiement_envoye", "paiement_recu"] | None = None,
    du: date | None = None,
    au: date | None = None,
) -> PageTransactions:
    service.lire_wallet_pour(utilisateur, wallet_id)  # 404 si le wallet n'est pas à cet agent
    items, suivant = service.historique(wallet_id, cursor, limit, type, du, au)
    return PageTransactions(items=[TransactionOut.model_validate(t) for t in items], next_cursor=suivant)


@router.patch("/{wallet_id}/kyc")
def changer_kyc(wallet_id: int, data: KycIn, service: Service, admin: Admin) -> WalletOut:
    return WalletOut.model_validate(service.changer_niveau_kyc(wallet_id, data.niveau))


@router.get("/{wallet_id}/plafond")
def plafond(wallet_id: int, service: Service, utilisateur: AgentOuAdmin) -> PlafondOut:
    wallet = service.lire_wallet_pour(utilisateur, wallet_id)
    return PlafondOut.model_validate(service.etat_plafond(wallet))
