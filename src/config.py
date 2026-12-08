from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

with open(ROOT / "config.yaml", encoding="utf-8") as f:
    CFG = yaml.safe_load(f)

SEED = CFG["seed"]

RAW_DIR = ROOT / CFG["paths"]["raw"]
INTERIM_DIR = ROOT / CFG["paths"]["interim"]
PROCESSED_DIR = ROOT / CFG["paths"]["processed"]
MODELS_DIR = ROOT / CFG["paths"]["models"]
FIGURES_DIR = ROOT / CFG["paths"]["figures"]
SQL_DIR = ROOT / CFG["paths"]["sql"]

for _d in (RAW_DIR, INTERIM_DIR, PROCESSED_DIR, MODELS_DIR, FIGURES_DIR):
    _d.mkdir(parents=True, exist_ok=True)
