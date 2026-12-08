import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

from src.config import CFG, MODELS_DIR, SEED
from src.features.build_features import CATEGORICAL, FEATURES, NUMERIC

MODEL_PATH = MODELS_DIR / "late_delivery_model.joblib"


def split(df):
    """Partición estratificada; devuelve índices para poder puntuar el resto."""
    train_idx, test_idx = train_test_split(
        df.index, test_size=CFG["model"]["test_size"], random_state=SEED, stratify=df["is_late"]
    )
    return df.loc[train_idx], df.loc[test_idx]


def build_pipeline():
    pre = ColumnTransformer(
        [
            ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CATEGORICAL),
            ("num", "passthrough", NUMERIC),
        ]
    )
    clf = HistGradientBoostingClassifier(
        random_state=SEED,
        class_weight="balanced",
        categorical_features=list(range(len(CATEGORICAL))),
        **CFG["model"]["params"],
    )
    return Pipeline([("pre", pre), ("clf", clf)])


def train(train_df):
    pipe = build_pipeline()
    pipe.fit(train_df[FEATURES], train_df["is_late"])
    return pipe


def save(pipe, path=MODEL_PATH):
    joblib.dump(pipe, path)


def load(path=MODEL_PATH):
    return joblib.load(path)
