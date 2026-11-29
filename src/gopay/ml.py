"""TD5 : le modèle de fraude en service. Chargement, score, explication."""

import json
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import shap

CATEGORIELLES = ("periode", "region")


class AjouterNuit:
    """Étape du modèle 1.1 : construit une variable à partir de l'heure brute."""
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        resultat = X.copy()
        resultat["nuit"] = ((resultat["heure"] >= 23) | (resultat["heure"] <= 5)).astype(int)
        return resultat


@dataclass
class ModeleFraude:
    pipeline: Any  # le Pipeline scikit-learn enregistré par entrainer.py
    explicateur: Any  # un shap.TreeExplainer sur le classifieur
    version: str
    seuil: float
    variables: list[str]

    def scorer(self, donnees: pd.DataFrame) -> np.ndarray[Any, Any]:
        """Probabilité de fraude de chaque ligne (données brutes, dans n'importe quel ordre de colonnes)."""
        return np.asarray(self.pipeline.predict_proba(donnees[self.variables])[:, 1])

    def expliquer(self, ligne: pd.DataFrame, nombre: int = 3) -> list[tuple[str, float]]:
        """Les variables qui ont le plus pesé sur le score de CETTE ligne, avec leur contribution SHAP.

        Une contribution positive pousse vers la fraude, une négative vers la normale.
        Les colonnes produites par le one-hot (periode_tabaski, periode_noel...) sont regroupées
        sous leur variable d'origine (periode), pour parler le langage du métier.
        """
        transformee = self.pipeline[:-1].transform(ligne[self.variables])
        valeurs = np.asarray(self.explicateur.shap_values(transformee))[0]
        noms = self.pipeline.named_steps["pretraitement"].get_feature_names_out()
        par_variable: dict[str, float] = {}
        for nom, valeur in zip(noms, valeurs, strict=True):
            origine = next((c for c in CATEGORIELLES if nom.startswith(f"{c}_")), nom)
            par_variable[origine] = par_variable.get(origine, 0.0) + float(valeur)
        tri = sorted(par_variable.items(), key=lambda kv: abs(kv[1]), reverse=True)
        return [(nom, round(valeur, 4)) for nom, valeur in tri[:nombre]]


def charger(dossier: Path) -> ModeleFraude:
    """Lit le modèle et ses métadonnées. Lève FileNotFoundError si le dossier n'existe pas."""
    metadonnees = json.loads((dossier / "metadonnees.json").read_text(encoding="utf-8"))
    pipeline = joblib.load(dossier / "modele.joblib")  # joblib exécute du code : seulement nos propres fichiers
    explicateur = shap.TreeExplainer(pipeline.named_steps["classifieur"])
    return ModeleFraude(
        pipeline=pipeline,
        explicateur=explicateur,
        version=metadonnees["version"],
        seuil=float(metadonnees["seuil"]),
        variables=list(metadonnees["variables"]),
    )


class Comparaisons:
    def __init__(self) -> None:
        self.total = 0
        self.desaccords = 0
        self.ecarts: list[float] = []
        self.derniers: deque[dict[str, object]] = deque(maxlen=20)

    def ajouter(self, reference: float, ombre: float, seuil: float = 0.8) -> None:
        self.total += 1
        self.ecarts.append(abs(reference - ombre))
        if (reference >= seuil) != (ombre >= seuil):
            self.desaccords += 1
            from datetime import UTC, datetime
            self.derniers.append({"score_reference": round(reference, 4), "score_ombre": round(ombre, 4),
                                  "horodatage": datetime.now(UTC).isoformat().replace("+00:00", "Z")})

    def resume(self) -> dict[str, object]:
        return {"reference": "1.0.0", "ombre": "1.1.0", "comparaisons": self.total,
                "desaccords": self.desaccords,
                "ecart_moyen": round(sum(self.ecarts) / len(self.ecarts), 4) if self.ecarts else 0.0,
                "derniers_desaccords": list(reversed(self.derniers))}
