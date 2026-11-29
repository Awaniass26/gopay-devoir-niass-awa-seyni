"""Les objets métier de Go Pay, tels qu'ils sont stockés en interne."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal


def maintenant() -> datetime:
    return datetime.now(UTC)


@dataclass
class Wallet:
    id: int
    nom: str
    telephone: str
    type: str  # "client" ou "marchand"
    region: str = "Dakar"
    solde: Decimal = Decimal("0")
    agent_id: int | None = None  # TD4 : l'agent qui a ouvert le wallet
    niveau_kyc: int = 1
    cree_le: datetime = field(default_factory=maintenant)


@dataclass
class Transfert:
    id: int
    expediteur_id: int
    beneficiaire_tel: str
    montant: Decimal
    frais: Decimal
    code_retrait: str
    statut: str = "en_attente"  # "en_attente", "retire" ou "annule"
    origine: str = "wallet"
    cree_le: datetime = field(default_factory=maintenant)
    annule_le: datetime | None = None


@dataclass
class Transaction:
    id: int
    wallet_id: int
    type: str  # "depot", "transfert", "paiement_envoye", "paiement_recu"
    montant: Decimal
    frais: Decimal
    solde_apres: Decimal
    reference: str | None = None
    cree_le: datetime = field(default_factory=maintenant)


@dataclass
class Utilisateur:
    """Un compte qui se connecte à l'API (TD4). Ce n'est pas un client de Go Pay."""

    id: int
    login: str
    empreinte: str  # empreinte Argon2 du mot de passe, jamais le mot de passe
    role: str  # "agent", "analyste" ou "admin"
    actif: bool = True
    version_jeton: int = 0  # incrémentée pour révoquer d'un coup tous les jetons du compte
