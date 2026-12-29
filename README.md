# Détection de fraude bancaire

Repérer les paiements par carte frauduleux quand ils ne représentent que **0,17 %** des transactions.

## Résultats
Test sur les 20 % de paiements les plus récents : 56 746 paiements, dont 74 fraudes.

| | Régression logistique | LightGBM |
|---|---|---|
| PR-AUC | 0,694 | **0,798** |
| Fraudes détectées (rappel) | 55 sur 74 (74 %) | 55 sur 74 (74 %) |
| Alertes justifiées (précision) | 59 % | **89 %** |
| Fausses alertes | 39 | **7** |
| Coût estimé | **3 220 €** | 3 945 € |

À rappel égal, LightGBM génère beaucoup moins de fausses alertes. Avec l'hypothèse de 5 € par alerte, la régression logistique coûte pourtant moins cher, car LightGBM manque des fraudes de montants plus élevés. Sans détection, le coût serait de 7 728 €.

## Méthode
1. **Nettoyage :** 1 081 doublons retirés, 283 726 paiements conservés.
2. **Découpage chronologique :** 60 % entraînement, 20 % validation, 20 % test.
3. **Seuil d'alerte :** choisi sur la validation pour minimiser le coût (montant des fraudes manquées + 5 € par alerte).
4. **Mesures adaptées :** PR-AUC, précision et rappel. L'accuracy serait trompeuse, car elle dépasse 99 % sans détecter aucune fraude.
5. **Suivi et interprétation :** MLflow et valeurs SHAP.

![Variables les plus influentes](images/shap.png)

## Limites
- Les données ne couvrent que deux jours, et le test ne contient que 74 fraudes : les écarts sont à interpréter avec prudence.
- Les variables V1 à V28 sont anonymisées : leur influence ne peut pas être expliquée en termes métier.
- Le coût de 5 € par alerte est une hypothèse, à remplacer par le coût réel de la banque.

## Architecture
```
creditcard.csv -> producteur -> Kafka (paiements) -> consommateur -> Kafka (alertes)
                                                          |
                                                    API FastAPI (LightGBM)
```
Le producteur rejoue les paiements du jeu de test un par un pour simuler un flux en direct.

## Lancer le projet
**Analyse :** ouvrir `detection_fraude.ipynb` dans Google Colab, puis *Exécution > Tout exécuter*.

**Système de détection :** Docker Desktop est nécessaire. Placer `creditcard.csv` ([Kaggle](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud), Machine Learning Group, ULB) dans `data/`, puis :

```bash
docker compose build api
docker compose run --rm entrainement
docker compose run --rm producteur
docker compose run --rm consommateur
```

L'API se teste aussi dans le navigateur : http://localhost:8000/docs

## Tests
Six tests (données, seuil, API) et la construction de l'image Docker sont lancés par GitHub Actions à chaque modification.

## Structure
- `detection_fraude.ipynb` : analyse et comparaison des modèles
- `src/entrainer.py` : entraînement et choix du seuil
- `src/api.py` : API de prédiction
- `src/producteur.py`, `src/consommateur.py` : flux Kafka
- `tests/` : tests automatiques
