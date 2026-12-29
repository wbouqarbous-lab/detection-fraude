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

## Lancer le projet
Ouvrir `detection_fraude.ipynb` dans Google Colab, puis *Exécution > Tout exécuter*. Les données sont téléchargées automatiquement depuis [Kaggle](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) (Machine Learning Group, ULB).
