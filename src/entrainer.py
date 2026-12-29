"""Entraine LightGBM, choisit le seuil sur la validation et enregistre le modele."""
import json
import os
from pathlib import Path

import lightgbm as lgb
import pandas as pd
from sklearn.metrics import average_precision_score, precision_score, recall_score

from fraude import PARAMS, VARIABLES, choisir_seuil, decouper, preparer


def entrainer(csv, dossier):
    train, valid, test = decouper(preparer(pd.read_csv(csv)))
    modele = lgb.LGBMClassifier(**PARAMS)
    modele.fit(train[VARIABLES], train["Class"], eval_X=valid[VARIABLES], eval_y=valid["Class"],
               callbacks=[lgb.early_stopping(150, verbose=False)])
    seuil = choisir_seuil(valid["Class"], modele.predict_proba(valid[VARIABLES])[:, 1], valid["Amount"])
    proba = modele.predict_proba(test[VARIABLES])[:, 1]
    alerte = proba >= seuil
    infos = {
        "seuil": seuil,
        "arbres": int(modele.best_iteration_),
        "test_fraudes": int(test["Class"].sum()),
        "test_pr_auc": round(float(average_precision_score(test["Class"], proba)), 4),
        "test_precision": round(float(precision_score(test["Class"], alerte, zero_division=0)), 4),
        "test_rappel": round(float(recall_score(test["Class"], alerte)), 4),
    }
    dossier = Path(dossier)
    dossier.mkdir(exist_ok=True)
    modele.booster_.save_model(str(dossier / "modele_fraude.txt"), num_iteration=modele.best_iteration_)
    (dossier / "infos.json").write_text(json.dumps(infos, indent=2), encoding="utf-8")
    return infos


if __name__ == "__main__":
    csv = Path(os.environ.get("CSV", "data/creditcard.csv"))
    if not csv.exists():
        raise SystemExit(f"Fichier introuvable : {csv}. Place creditcard.csv dans le dossier data.")
    print("Entrainement en cours...", flush=True)
    print(json.dumps(entrainer(csv, os.environ.get("DOSSIER_MODELE", "modele")), indent=2))
    print("Modele enregistre.")
