"""TD4 : connexion, renouvellement, déconnexion et gestion des comptes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import OAuth2PasswordRequestForm

from gopay.audit import JournalAudit
from gopay.dependencies import Admin, JetonCourant, get_audit, get_repository
from gopay.errors import LoginDejaUtilise, RessourceIntrouvable
from gopay.repository import MemoireRepository
from gopay.schemas import JetonsOut, RefreshIn, UtilisateurIn, UtilisateurOut
from gopay.securite import authentifier, emettre_paire, hacher, limiteur, renouveler, revoquer_access

router = APIRouter(tags=["Authentification"])
Repo = Annotated[MemoireRepository, Depends(get_repository)]


@router.post("/auth/token")
@limiteur.limit("5/minute")
def se_connecter(
    request: Request,  # exigé par slowapi pour connaître l'adresse du client
    response: Response,  # exigé par slowapi pour ajouter les en-têtes X-RateLimit-*
    formulaire: Annotated[OAuth2PasswordRequestForm, Depends()],
    repo: Repo,
    audit: Annotated[JournalAudit, Depends(get_audit)],
) -> JetonsOut:
    """Password flow d'OAuth2 : formulaire username / password, renvoie une paire de jetons."""
    try:
        utilisateur = authentifier(repo, formulaire.username, formulaire.password)
    except Exception as exc:
        if getattr(exc, "status", None) == 401:
            audit.ajouter("connexion_echouee", formulaire.username, request.client.host if request.client else "?",
                          request.method, request.url.path)
        raise
    return JetonsOut.model_validate(emettre_paire(repo, utilisateur))


@router.post("/auth/refresh")
def renouveler_jetons(data: RefreshIn, repo: Repo) -> JetonsOut:
    return JetonsOut.model_validate(renouveler(repo, data.refresh_token))


@router.post("/auth/logout", status_code=204)
def se_deconnecter(jeton: JetonCourant, repo: Repo) -> None:
    revoquer_access(repo, jeton[1])


@router.get("/v1/moi")
def moi(jeton: JetonCourant) -> UtilisateurOut:
    return UtilisateurOut.model_validate(jeton[0])


@router.post("/v1/admin/utilisateurs", status_code=201)
def creer_utilisateur(data: UtilisateurIn, admin: Admin, repo: Repo) -> UtilisateurOut:
    if repo.utilisateur(data.login) is not None:
        raise LoginDejaUtilise(f"Le login {data.login} existe déjà.")
    return UtilisateurOut.model_validate(repo.creer_utilisateur(data.login, hacher(data.mot_de_passe), data.role))


@router.post("/v1/admin/utilisateurs/{login}/desactiver")
def desactiver(login: str, admin: Admin, repo: Repo) -> UtilisateurOut:
    utilisateur = repo.utilisateur(login)
    if utilisateur is None:
        raise RessourceIntrouvable(f"Aucun compte {login}.")
    utilisateur.actif = False
    utilisateur.version_jeton += 1  # tous ses jetons, access et refresh, sont refusés immédiatement
    return UtilisateurOut.model_validate(utilisateur)


@router.get("/v1/admin/audit")
def audit_admin(admin: Admin, audit: Annotated[JournalAudit, Depends(get_audit)],
                type: str | None = None, limit: int = 50) -> dict[str, object]:
    return {"items": [e.__dict__ for e in audit.lister(type, min(limit, 200))]}
