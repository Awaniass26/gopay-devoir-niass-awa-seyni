"""Un agent de DÉMONSTRATION : se connecte en WebSocket et affiche les alertes reçues.

Lancement (l'API doit tourner avec les comptes de démonstration) : uv run --env-file .env python agent_demo.py
"""

import asyncio
import json
import os

import httpx
import websockets

API = "127.0.0.1:8000"


async def ecouter(login: str) -> None:
    # TD4 : d'abord un jeton, puis le canal de CET agent, avec le jeton dans l'URL.
    async with httpx.AsyncClient(base_url=f"http://{API}") as http:
        r = await http.post("/auth/token", data={"username": login, "password": os.environ["GOPAY_MDP_DEMO"]})
        jeton = r.raise_for_status().json()["access_token"]
        moi = (await http.get("/v1/moi", headers={"Authorization": f"Bearer {jeton}"})).json()
    async with websockets.connect(f"ws://{API}/ws/agents/{moi['id']}?token={jeton}") as ws:
        print(f"Agent {login} (id {moi['id']}) connecté, en attente d'alertes (Ctrl + C pour quitter)")
        async for message in ws:
            print("Alerte reçue :", json.loads(message))


asyncio.run(ecouter("awa"))
