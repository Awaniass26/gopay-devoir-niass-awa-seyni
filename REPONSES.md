# Réponses écrites

## Partie 1

### Q1. Idempotence et concurrence

La clé d’idempotence identifie la même opération logique. Si la réponse est perdue, le rejeu renvoie la réponse mémorisée et ne débite pas une deuxième fois. Une autre requête avec la même clé mais un autre corps est refusée.

Le verrou par wallet protège « lire, vérifier, débiter, écrire » contre deux transferts simultanés. L’idempotence protège les rejeux réseau ; le verrou protège les opérations concurrentes : aucun des deux ne suffit seul.

### Q2. Choisir une technologie d'API

REST convient au solde mobile (ressource HTTP simple). GraphQL convient au tableau de bord (plusieurs objets liés en une requête). gRPC convient à FraudCheck (protobuf compact et deadline). Un webhook prévient le serveur du marchand. SSE pousse le statut du transfert dans une connexion HTTP ouverte.

### Q3. Authentification et autorisation

Awa obtient un access token court et un refresh token avec `/auth/token`. Le JWT contient notamment `sub`, `role`, `type`, `ver`, `iat`, `exp` et `jti`. FastAPI vérifie d’abord le Bearer token (401), puis le rôle (403), puis la propriété. Un wallet d’un autre agent donne 404 pour ne pas révéler son existence.

### Q4. Robustesse face aux services externes

Le timeout évite un blocage infini. La relance exponentielle traite les pannes temporaires ; le jitter désynchronise les clients. La deadline gRPC impose une limite globale. Sans jitter, tous relanceraient en même temps pendant la Tabaski et aggraveraient la panne. R13 laisse passer les petits montants mais refuse les montants risqués si FraudCheck est indisponible.

### Q5. Servir un modèle

Le chargement dans `lifespan` évite de reconstruire le modèle à chaque requête. Le Pipeline garantit le même prétraitement en production. Le découpage par mois évite la fuite temporelle. `/v1/predict` est synchrone pour laisser FastAPI déplacer le calcul CPU dans un thread. `/health` vérifie la vie du processus, tandis que `/ready` vérifie que le modèle est chargé.

## Partie 2 (facultatif)

Choix de conception : le modèle 1.0.0 reste la référence (PR-AUC 0,525 ; rappel 0,0625 ; précision 0,8889). Le modèle 1.1.0 obtient PR-AUC 0,5134 ; rappel 0,0391 ; précision 0,7143. Je conserverais donc 1.0.0 jusqu’à obtenir un rappel au moins égal et un taux de désaccord faible sur plusieurs mois.
