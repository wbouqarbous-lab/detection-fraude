"""Lit les paiements dans Kafka, interroge l'API et publie les alertes dans un autre topic."""
import json
import os
import time

import numpy as np
import requests
from confluent_kafka import Consumer, Producer

KAFKA = os.environ.get("KAFKA", "kafka:9092")
API = os.environ.get("API", "http://api:8000")

consommateur = Consumer({"bootstrap.servers": KAFKA, "group.id": "detection-fraude", "auto.offset.reset": "earliest"})
consommateur.subscribe(["paiements"])
alertes = Producer({"bootstrap.servers": KAFKA})
session = requests.Session()
vp = fp = fn = 0
latences = []
dernier = time.time()
print("En attente de paiements...", flush=True)
try:
    while True:
        message = consommateur.poll(1.0)
        if message is None:
            if time.time() - dernier > 60:
                raise SystemExit("Aucun message depuis 60 secondes : lancer d'abord le producteur.")
            continue
        if message.error():
            print("Kafka :", message.error(), flush=True)
            continue
        dernier = time.time()
        contenu = json.loads(message.value())
        if contenu["type"] == "debut":
            vp = fp = fn = 0
            latences = []
            continue
        if contenu["type"] == "fin":
            break
        t = time.perf_counter()
        reponse = session.post(f"{API}/predire", json=contenu["paiement"], timeout=10)
        reponse.raise_for_status()
        latences.append((time.perf_counter() - t) * 1000)
        alerte, fraude = reponse.json()["alerte"], contenu["verite"] == 1
        vp, fp, fn = vp + (alerte and fraude), fp + (alerte and not fraude), fn + (fraude and not alerte)
        if alerte:
            alertes.produce("alertes", json.dumps({**reponse.json(), "montant": contenu["paiement"]["Amount"]}).encode())
            alertes.poll(0)
        if len(latences) % 5000 == 0:
            print(f"{len(latences)} paiements traites, {vp + fp} alertes", flush=True)
finally:
    alertes.flush(10)
    consommateur.close()

print(json.dumps({
    "paiements_traites": len(latences), "alertes": vp + fp, "fraudes_detectees": vp, "fraudes_manquees": fn,
    "fausses_alertes": fp,
    "latence_api_mediane_ms": round(float(np.median(latences)), 1) if latences else None,
    "latence_api_p95_ms": round(float(np.percentile(latences, 95)), 1) if latences else None,
}, indent=2))
