"""Envoie dans Kafka les paiements du jeu de test, un par un, comme s'ils arrivaient en direct."""
import json
import os

import pandas as pd
from confluent_kafka import Producer

from fraude import COLONNES_V, decouper, preparer

LIMITE = int(os.environ.get("LIMITE", 0))  # 0 = tous les paiements du test

_, _, test = decouper(preparer(pd.read_csv(os.environ.get("CSV", "data/creditcard.csv"))))
if LIMITE:
    test = test.head(LIMITE)
producteur = Producer({"bootstrap.servers": os.environ.get("KAFKA", "kafka:9092"), "linger.ms": 5})


def envoyer(message):
    while True:
        try:
            # Meme cle = meme partition : Kafka garantit alors l'ordre des messages
            producteur.produce("paiements", json.dumps(message).encode(), key="demo")
            producteur.poll(0)
            return
        except BufferError:
            producteur.poll(0.5)


envoyer({"type": "debut"})
for ligne in test[["Time", "Amount", "Class", *COLONNES_V]].to_dict("records"):
    # "verite" sert uniquement a evaluer le systeme : elle n'est jamais envoyee a l'API
    verite = int(ligne.pop("Class"))
    envoyer({"type": "paiement", "paiement": ligne, "verite": verite})
envoyer({"type": "fin"})
restants = producteur.flush(60)
if restants:
    raise SystemExit(f"{restants} messages non envoyes a Kafka.")
print(f"{len(test)} paiements envoyes dans Kafka, dont {int(test['Class'].sum())} fraudes.")
