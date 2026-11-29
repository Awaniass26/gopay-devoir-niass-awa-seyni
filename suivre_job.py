"""Petit client SSE : soumet un CSV et affiche chaque événement du job."""

import json
import os
from pathlib import Path

import httpx


def main() -> None:
    base = os.environ.get("GOPAY_URL", "http://127.0.0.1:8000")
    with httpx.Client(base_url=base, timeout=None) as client:
        token_response = client.post(
            "/auth/token", data={"username": "ibrahima", "password": os.environ["GOPAY_MDP_DEMO"]}
        )
        token_response.raise_for_status()
        token = token_response
        bearer = {"Authorization": f"Bearer {token.json()['access_token']}"}
        with Path("data/transactions_fetes.csv").open("rb") as fichier:
            reponse = client.post("/v1/predict/batch", files={"fichier": fichier}, headers=bearer)
        reponse.raise_for_status()
        job_id = reponse.json()["job_id"]
        with client.stream("GET", f"/jobs/{job_id}/flux", headers=bearer) as flux:
            for ligne in flux.iter_lines():
                if ligne.startswith("data: "):
                    print(json.loads(ligne[6:]))
                    if '"statut": "done"' in ligne or '"statut": "failed"' in ligne:
                        break


if __name__ == "__main__":
    main()
