"""Descarga el dataset real de Olist (e-commerce brasileño, 2016-2018).

    python scripts/download_data.py                  # espejo público en Hugging Face
    python scripts/download_data.py --source kaggle  # requiere kaggle.json
"""
import argparse
import subprocess
import sys
import zipfile
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import CFG, RAW_DIR

MIRROR = "https://huggingface.co/datasets/miminmoons/olist-ecommerce-for-delivery-and-review-prediction/resolve/main/data/"


def from_mirror():
    for name in CFG["data"]["files"].values():
        dest = RAW_DIR / name
        if dest.exists():
            continue
        print(f"Descargando {name}")
        with requests.get(MIRROR + name, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(dest, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)


def from_kaggle():
    subprocess.run(
        [sys.executable, "-m", "kaggle", "datasets", "download", "-d", CFG["data"]["kaggle_dataset"], "-p", str(RAW_DIR)],
        check=True,
    )
    for z in RAW_DIR.glob("*.zip"):
        with zipfile.ZipFile(z) as f:
            f.extractall(RAW_DIR)
        z.unlink()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["mirror", "kaggle"], default="mirror")
    args = ap.parse_args()
    from_kaggle() if args.source == "kaggle" else from_mirror()
    print(f"Datos en {RAW_DIR}")
