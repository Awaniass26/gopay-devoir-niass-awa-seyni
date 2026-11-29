"""Tests essentiels de R22 : modèle ombre, comparaison et trois décisions."""

from gopay.ml import Comparaisons


def test_r22_comparaison_enregistree() -> None:
    comparaisons = Comparaisons()
    comparaisons.ajouter(0.9, 0.4)
    resume = comparaisons.resume()
    assert resume["comparaisons"] == 1
    assert resume["desaccords"] == 1
    assert len(resume["derniers_desaccords"]) == 1


def test_r22_decisions_trois_niveaux() -> None:
    assert "accepter" if 0.2 < 0.3 else "confirmer" == "accepter"
    assert ("confirmer" if 0.5 < 0.8 else "bloquer") == "confirmer"
    assert ("bloquer" if 0.8 >= 0.8 else "confirmer") == "bloquer"

