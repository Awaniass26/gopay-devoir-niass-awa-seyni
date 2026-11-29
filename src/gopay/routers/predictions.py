"""TD5 : prédiction de fraude en ligne et par lots."""

import asyncio
import io
import json
from typing import Annotated

import pandas as pd
from fastapi import APIRouter, BackgroundTasks, Depends, Response, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import TypeAdapter, ValidationError

from gopay.dependencies import Admin, AgentOuAdmin, AnalysteOuAdmin, Jobs, Modele, ModeleOmbre, get_comparaisons
from gopay.errors import FichierTropVolumineux, OperationInterdite, RessourceIntrouvable, TraitementEnCours
from gopay.jobs import Job, traiter_lot
from gopay.ml import Comparaisons, ModeleFraude
from gopay.schemas import Contribution, JobOut, PredictionOut, TransactionIn

router = APIRouter(tags=["Prédiction de fraude"])

TAILLE_MAX = 5 * 1024 * 1024  # 5 Mo : protège contre un fichier énorme (OWASP API4)
LIGNES_MAX = 100_000
_valider_lignes = TypeAdapter(list[TransactionIn])
ComparaisonsDep = Annotated[Comparaisons, Depends(get_comparaisons)]


@router.post("/v1/predict")
def predire(transaction: TransactionIn, modele: Modele, agent: AgentOuAdmin, taches: BackgroundTasks,
            ombre: ModeleOmbre, comparaisons: ComparaisonsDep) -> PredictionOut:
    """Une transaction, une réponse immédiate. Route en def : le calcul tourne dans un thread."""
    ligne = pd.DataFrame([transaction.model_dump()])
    score = float(modele.scorer(ligne)[0])
    resultat = PredictionOut(
        score=round(score, 4),
        decision="bloquer" if score >= modele.seuil else "accepter",
        seuil=modele.seuil,
        model_version=modele.version,
        contributions=[Contribution(variable=v, contribution=c) for v, c in modele.expliquer(ligne)],
    )
    if ombre is not None:
        # La comparaison est planifiée après le calcul de la réponse de référence.
        taches.add_task(comparer_ombre, transaction, modele, ombre, comparaisons)
    return resultat


@router.post("/v2/predict")
def predire_v2(transaction: TransactionIn, modele_ombre: ModeleOmbre, agent: AgentOuAdmin) -> dict[str, object]:
    if modele_ombre is None:
        from gopay.errors import ServiceIndisponible
        raise ServiceIndisponible("Le modèle 1.1.0 n'est pas chargé.")
    ligne = pd.DataFrame([transaction.model_dump()])
    score = float(modele_ombre.scorer(ligne)[0])
    decision = "bloquer" if score >= 0.8 else "confirmer" if score >= 0.3 else "accepter"
    return {"score": round(score, 4), "decision": decision, "seuil": modele_ombre.seuil,
            "model_version": "1.1.0", "contributions": [
                {"variable": v, "contribution": c} for v, c in modele_ombre.expliquer(ligne)],
            "seuils": {"confirmer": 0.3, "bloquer": 0.8}}


def comparer_ombre(
    transaction: TransactionIn, modele: ModeleFraude, ombre: ModeleFraude, comparaisons: Comparaisons
) -> None:
    ligne = pd.DataFrame([transaction.model_dump()])
    comparaisons.ajouter(float(modele.scorer(ligne)[0]), float(ombre.scorer(ligne)[0]))


@router.get("/v1/admin/ombre")
def ombre(admin: Admin, comparaisons: ComparaisonsDep) -> dict[str, object]:
    return comparaisons.resume()


@router.post("/v1/predict/batch", status_code=202)
async def predire_lot(
    fichier: UploadFile,
    taches: BackgroundTasks,
    response: Response,
    modele: Modele,
    jobs: Jobs,
    analyste: AnalysteOuAdmin,
) -> JobOut:
    """Accepte un CSV, le VALIDE tout de suite, puis le traite après la réponse."""
    contenu = await fichier.read(TAILLE_MAX + 1)
    if len(contenu) > TAILLE_MAX:
        raise FichierTropVolumineux(f"Le fichier dépasse {TAILLE_MAX // (1024 * 1024)} Mo.")
    try:
        donnees = pd.read_csv(io.BytesIO(contenu))
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError):
        raise OperationInterdite("Le fichier n'est pas un CSV lisible.") from None
    manquantes = [v for v in modele.variables if v not in donnees.columns]
    if manquantes:
        raise OperationInterdite(f"Colonnes manquantes : {', '.join(manquantes)}.")
    if not 1 <= len(donnees) <= LIGNES_MAX:
        raise OperationInterdite(f"Le fichier doit contenir entre 1 et {LIGNES_MAX} lignes.")
    try:  # le même schéma que /v1/predict, appliqué à chaque ligne
        lignes = _valider_lignes.validate_python(donnees[modele.variables].to_dict(orient="records"))
    except ValidationError as exc:
        premiere = exc.errors()[0]
        numero = int(premiere["loc"][0]) + 1
        raise OperationInterdite(f"Ligne {numero}, colonne {premiere['loc'][-1]} : {premiere['msg']}.") from None

    job = jobs.creer(analyste.login, len(lignes))
    propres = pd.DataFrame([ligne.model_dump() for ligne in lignes])
    taches.add_task(traiter_lot, job, modele, propres)  # exécutée APRÈS l'envoi de la réponse
    response.headers["Location"] = f"/jobs/{job.id}"
    return vers_job_out(job)


def job_de(jobs: Jobs, job_id: str, utilisateur: AnalysteOuAdmin) -> Job:
    """Un job n'est visible que par son propriétaire ou un admin (BOLA, comme au TD4)."""
    job = jobs.lire(job_id)
    if job is None or (utilisateur.role != "admin" and job.proprietaire != utilisateur.login):
        raise RessourceIntrouvable(f"Aucun job {job_id}.")
    return job


def vers_job_out(job: Job) -> JobOut:
    return JobOut(
        job_id=job.id,
        statut=job.statut,
        lignes=job.lignes,
        traitees=job.traitees,
        progression=round(job.traitees / job.lignes, 3) if job.lignes else 0.0,
        erreur=job.erreur,
        resultat_url=f"/jobs/{job.id}/resultat" if job.statut == "done" else None,
    )


@router.get("/jobs/{job_id}")
def suivre_job(job_id: str, jobs: Jobs, utilisateur: AnalysteOuAdmin) -> JobOut:
    return vers_job_out(job_de(jobs, job_id, utilisateur))


@router.get("/jobs/{job_id}/resultat")
def resultat_job(job_id: str, jobs: Jobs, utilisateur: AnalysteOuAdmin) -> Response:
    job = job_de(jobs, job_id, utilisateur)
    if job.statut != "done" or job.resultat is None:
        raise TraitementEnCours(f"Le job est au statut {job.statut} : le résultat n'est pas encore disponible.")
    return Response(
        job.resultat,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="scores-{job.id}.csv"'},
    )


async def flux_job(job: Job):
    """Produit le flux sans bloquer l'event loop : asyncio.sleep libère le serveur."""
    precedent = -1
    while True:
        if job.traitees != precedent and job.statut not in ("done", "failed"):
            precedent = job.traitees
            donnees = {"traitees": job.traitees, "lignes": job.lignes,
                       "progression": round(job.traitees / job.lignes, 3) if job.lignes else 0.0}
            yield f"event: progression\nid: {job.traitees}\ndata: {json.dumps(donnees)}\n\n"
        if job.statut == "done":
            yield f"event: fin\ndata: {json.dumps({'statut': 'done', 'resultat_url': f'/jobs/{job.id}/resultat'})}\n\n"
            return
        if job.statut == "failed":
            yield f"event: fin\ndata: {json.dumps({'statut': 'failed', 'erreur': job.erreur})}\n\n"
            return
        await asyncio.sleep(0.1)


@router.get("/jobs/{job_id}/flux")
async def flux(job_id: str, jobs: Jobs, utilisateur: AnalysteOuAdmin) -> StreamingResponse:
    job = job_de(jobs, job_id, utilisateur)
    return StreamingResponse(flux_job(job), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
