"""Shared configuration, deterministic file output and project paths."""
from __future__ import annotations
import hashlib
import json
import logging
from pathlib import Path
from typing import Any
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
REGIONS = ["Northland", "Auckland", "Waikato", "Bay of Plenty", "Gisborne", "Hawke's Bay", "Taranaki", "Manawatū-Whanganui", "Wellington", "Tasman", "Nelson", "Marlborough", "West Coast", "Canterbury", "Otago", "Southland"]


def config() -> dict[str, Any]:
    """Read the versioned project configuration, independent of working directory."""
    return yaml.safe_load((ROOT / "config/config.yaml").read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    """Hash file content without relying on modification times."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: Any) -> None:
    """Serialise strict JSON with stable line endings and readable Unicode."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False, default=str) + "\n", encoding="utf-8")


def save_frame(name: str, frame: pd.DataFrame, area: str = "processed") -> None:
    """Save ISO-date CSVs; report display dates use NZ conventions."""
    directory = ROOT / "data" / area
    directory.mkdir(parents=True, exist_ok=True)
    frame.to_csv(directory / f"{name}.csv", index=False, lineterminator="\n", date_format="%Y-%m-%d", float_format="%.10f")


def setup() -> None:
    """Create project-owned folders and an ordinary UTF-8 pipeline log."""
    for name in ["data/raw", "data/processed", "data/sample", "models", "reports/figures", "reports/screenshots", "outputs/project3", "powerbi", "tests/schemas", "sql/tsql", "sql/duckdb", "notebooks", "scripts", "logs", "tmp"]:
        (ROOT / name).mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", handlers=[logging.StreamHandler(), logging.FileHandler(ROOT / "logs/pipeline.log", mode="w", encoding="utf-8")], force=True)
