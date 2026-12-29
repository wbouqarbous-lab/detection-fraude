"""API qui donne la probabilite de fraude d'un paiement."""
import json
import os
from pathlib import Path

import lightgbm as lgb
from fastapi import FastAPI
from pydantic import BaseModel, Field, create_model

from fraude import COLONNES_V

DOSSIER = Path(os.environ.get("DOSSIER_MODELE", "modele"))
if not (DOSSIER / "modele_fraude.txt").exists():
    raise SystemExit("Modele introuvable : lancer d'abord l'entrainement.")
modele = lgb.Booster(model_file=str(DOSSIER / "modele_fraude.txt"))
seuil = json.loads((DOSSIER / "infos.json").read_text(encoding="utf-8"))["seuil"]

Paiement = create_model(
    "Paiement",
    Time=(float, Field(ge=0, description="Secondes depuis le premier paiement")),
    Amount=(float, Field(ge=0, description="Montant du paiement")),
    **{v: (float, ...) for v in COLONNES_V},
)


class Reponse(BaseModel):
    probabilite: float
    alerte: bool


app = FastAPI(title="Detection de fraude bancaire")


@app.get("/sante")
def sante():
    return {"statut": "ok"}


@app.post("/predire", response_model=Reponse)
def predire(paiement: Paiement):
    p = paiement.model_dump()
    ligne = [[p[v] for v in COLONNES_V] + [p["Amount"], (p["Time"] / 3600) % 24]]
    proba = float(modele.predict(ligne, num_threads=1)[0])
    return {"probabilite": proba, "alerte": proba >= seuil}
