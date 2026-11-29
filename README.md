# Devoir Go Pay – M2 DATA-IA

- **Nom** : NIASS
- **Prénom** : AWA SEYNI
- **Classe** : M2 DATA-IA, ISM Dakar

> Remplacez les deux « À COMPLÉTER » ci-dessus, puis commitez **dès le début de l'épreuve**.
> Ces trois lignes sont lues automatiquement : ne changez ni leur ordre ni leur format.

## Point de départ

Ce dépôt est la correction officielle du TD5 (tag `td5`) : API Go Pay avec REST, GraphQL, FraudCheck (gRPC),
WebSocket, SSE, webhooks, authentification JWT et modèle de fraude 1.0.0.

## Installer, configurer, lancer

```bash
uv sync
uv run pytest -q                 # 61 tests : ils doivent passer avant de commencer
cp .env.example .env             # Windows : copy .env.example .env, puis remplacer les valeurs
uv run --env-file .env fastapi dev src/gopay/main.py
```

Comptes de démonstration (mot de passe : la valeur de `GOPAY_MDP_DEMO`) : `fatou` (admin), `awa` et `moussa`
(agents), `ibrahima` (analyste).

## Rendu

1. Tag `devoir` poussé avant la date limite : `git tag devoir` puis `git push origin main --tags`.
2. E-mail à `techbadji@gmail.com`, objet exact `DEVOIR-M2-DATA-IA`, avec le lien de ce dépôt et vos nom et prénom
   dans le corps.

## Notes du candidat (facultatif)

Choix de conception, limites connues, exercices non terminés.

## Fonctionnalités ajoutées

- R16 : plafonds journaliers selon le niveau KYC, avec contrôle sous verrou.
- R17–R18 : annulation d’un transfert avant retrait, remboursement du montant hors frais et idempotence.
- R19–R20 : limite de 20 transferts par minute et par agent, journal d’audit limité aux 10 000 derniers événements.
- R21 : suivi SSE des jobs avec événements de progression et de fin (`GET /jobs/{id}/flux`).
- R22 : entraînement versionné, modèle 1.1.0 en mode ombre et endpoint `/v2/predict`.

## Tests et lancement

```bash
uv sync
uv run pytest -q
uv run ruff check .
uv run --env-file .env fastapi run src/gopay/main.py
```

Le script `suivre_job.py` se connecte avec `ibrahima`, envoie le CSV de démonstration et affiche les événements SSE. Il utilise `GOPAY_URL` et `GOPAY_MDP_DEMO`.

### Conclusion modèle

Le modèle 1.0.0 reste la référence : PR-AUC 0,525, rappel 0,0625 et précision 0,8889. Le modèle 1.1.0 obtient PR-AUC 0,5134, rappel 0,0391 et précision 0,7143. Je conserverais 1.0.0 jusqu’à ce que la nouvelle version obtienne au minimum un rappel équivalent et un faible taux de désaccord sur plusieurs périodes de test.
