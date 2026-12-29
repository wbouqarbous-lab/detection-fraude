"""Tests sur des donnees artificielles : aucune donnee bancaire n'est necessaire."""
import importlib

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from entrainer import entrainer
from fraude import COLONNES_V, COUT_ALERTE, choisir_seuil, cout, decouper, preparer


@pytest.fixture(scope="session")
def brut():
    r = np.random.default_rng(0)
    n = 6000
    y = (r.random(n) < 0.03).astype(int)
    v = r.normal(size=(n, 28))
    v[:, :4] += 2.0 * y[:, None]
    df = pd.DataFrame(v, columns=COLONNES_V)
    df["Time"], df["Amount"], df["Class"] = r.permutation(n) * 10.0, r.gamma(1, 90, n), y
    return df


@pytest.fixture(scope="session")
def client(brut, tmp_path_factory):
    dossier = tmp_path_factory.mktemp("modele")
    csv = dossier / "faux.csv"
    brut.to_csv(csv, index=False)
    entrainer(csv, dossier)
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("DOSSIER_MODELE", str(dossier))
        yield TestClient(importlib.import_module("api").app)


def test_decoupage_chronologique(brut):
    train, valid, test = decouper(preparer(brut))
    assert train["Time"].max() < valid["Time"].min() and valid["Time"].max() < test["Time"].min()


def test_doublons_retires(brut):
    assert len(preparer(pd.concat([brut, brut.head(10)]))) == len(brut)


def test_cout():
    # une fraude de 100 detectee (1 alerte), une fraude de 40 manquee
    assert cout([1, 1, 0], [0.9, 0.1, 0.1], [100, 40, 10], 0.5) == 40 + COUT_ALERTE


def test_seuil_separe_les_fraudes():
    seuil = choisir_seuil(np.array([0] * 95 + [1] * 5), np.r_[np.linspace(0, 0.4, 95), np.full(5, 0.9)], np.full(100, 200.0))
    assert 0.4 < seuil <= 0.9


def test_api_detecte_une_fraude_evidente(client):
    normal = {"Time": 0, "Amount": 20, **{v: 0.0 for v in COLONNES_V}}
    suspect = {**normal, **{v: 3.0 for v in COLONNES_V[:4]}}
    a, b = (client.post("/predire", json=p).json() for p in (normal, suspect))
    assert not a["alerte"] and b["alerte"] and b["probabilite"] > a["probabilite"]


def test_api_refuse_un_paiement_incomplet(client):
    assert client.post("/predire", json={"Time": 0, "Amount": 20}).status_code == 422
