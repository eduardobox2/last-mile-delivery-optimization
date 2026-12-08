"""Genera los gráficos estáticos que usa el README en reports/figures."""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import FIGURES_DIR, PROCESSED_DIR
from src.visualization.plots import CLAY, FEATURE_LABELS, INK, MUTED, PAPER, PETROL, SAGE, SAND

plt.rcParams.update(
    {
        "figure.facecolor": PAPER, "axes.facecolor": PAPER, "savefig.facecolor": PAPER,
        "axes.edgecolor": SAND, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
        "text.color": INK, "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
    }
)


def late_by_state(df):
    g = df.groupby("customer_state").agg(n=("is_late", "size"), late=("is_late", "mean")).query("n >= 500").sort_values("late")
    fig, ax = plt.subplots(figsize=(7, 5.2))
    ax.barh(g.index, g["late"], color=[CLAY if v > 0.10 else SAGE for v in g["late"]])
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_title("Pedidos tardíos por estado de destino", loc="left", fontsize=14, color=INK)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "retrasos_por_estado.png", dpi=160)


def monthly(df):
    m = df.groupby(df["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()).agg(late=("is_late", "mean"), n=("is_late", "size"))
    m = m[m["n"] >= 200]
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.bar(m.index, m["n"] / m["n"].max() * m["late"].max(), width=20, color=SAND)
    ax.plot(m.index, m["late"], color=CLAY, lw=2.6, marker="o", ms=4)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    ax.set_title("Tasa de retraso por mes de compra", loc="left", fontsize=14, color=INK)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "retrasos_por_mes.png", dpi=160)


def importance():
    imp = pd.read_csv(PROCESSED_DIR / "feature_importance.csv").head(8).iloc[::-1].copy()
    labels = imp["feature"].map(lambda f: FEATURE_LABELS.get(f, f))
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.barh(labels, imp["importance"], color=PETROL)
    ax.set_title("Variables que explican el retraso", loc="left", fontsize=14, color=INK)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "importancia_variables.png", dpi=160)


if __name__ == "__main__":
    data = pd.read_parquet(PROCESSED_DIR / "deliveries.parquet")
    late_by_state(data)
    monthly(data)
    importance()
    print(f"Figuras en {FIGURES_DIR}")
