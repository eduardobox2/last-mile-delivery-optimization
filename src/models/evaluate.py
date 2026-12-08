import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from src.config import CFG, SEED
from src.features.build_features import FEATURES


def evaluate(pipe, df, threshold=None):
    threshold = threshold if threshold is not None else CFG["model"]["threshold"]
    proba = pipe.predict_proba(df[FEATURES])[:, 1]
    pred = (proba >= threshold).astype(int)
    y = df["is_late"]
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    return {
        "threshold": threshold,
        "roc_auc": float(roc_auc_score(y, proba)),
        "pr_auc": float(average_precision_score(y, proba)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred)),
        "f1": float(f1_score(y, pred)),
        "late_rate": float(y.mean()),
        "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def feature_importance(pipe, df, n=2000):
    sample = df.sample(min(n, len(df)), random_state=SEED)
    res = permutation_importance(
        pipe, sample[FEATURES], sample["is_late"], scoring="roc_auc", n_repeats=5, random_state=SEED
    )
    return (
        pd.DataFrame({"feature": FEATURES, "importance": res.importances_mean})
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )


def threshold_table(pipe, df, thresholds=None):
    thresholds = thresholds if thresholds is not None else np.arange(0.1, 0.9, 0.05)
    return pd.DataFrame([{**evaluate(pipe, df, t), "confusion": None} for t in thresholds]).drop(columns="confusion")
