"""Fonctions communes : preparation des donnees, decoupage et choix du seuil."""
import numpy as np

COUT_ALERTE = 5.0  # hypothese : cout de verification d'une alerte, en euros
COLONNES_V = [f"V{i}" for i in range(1, 29)]
VARIABLES = COLONNES_V + ["Amount", "heure"]
PARAMS = dict(n_estimators=2000, learning_rate=0.02, num_leaves=15, min_child_samples=50, subsample=0.8,
              subsample_freq=1, colsample_bytree=0.6, reg_lambda=10.0, random_state=42, verbose=-1,
              metric="average_precision")


def preparer(brut):
    df = brut.drop_duplicates().sort_values("Time", kind="stable").reset_index(drop=True)
    df["heure"] = (df["Time"] / 3600) % 24
    return df


def decouper(df):
    """60 % entrainement, 20 % validation, 20 % test, dans l'ordre du temps."""
    i, j = int(len(df) * 0.60), int(len(df) * 0.80)
    return df.iloc[:i], df.iloc[i:j], df.iloc[j:]


def cout(verite, proba, montant, seuil):
    """Montant des fraudes manquees + cout de toutes les alertes."""
    verite, proba, montant = map(np.asarray, (verite, proba, montant))
    alerte = proba >= seuil
    return float(montant[(verite == 1) & ~alerte].sum() + COUT_ALERTE * alerte.sum())


def choisir_seuil(verite, proba, montant):
    grille = np.append(np.unique(np.quantile(proba, np.linspace(0.90, 1, 1000))), 1.01)
    return float(min(grille, key=lambda s: cout(verite, proba, montant, s)))
