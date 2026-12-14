"""Loading the YAML settings file."""
from __future__ import annotations

import copy
from pathlib import Path

import yaml

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config.yaml"


def load_config(path: str | Path | None = None) -> dict:
    path = Path(path) if path else DEFAULT_CONFIG
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["_path"] = str(path)
    return cfg


def save_config(cfg: dict, path: str | Path | None = None) -> None:
    path = Path(path or cfg.get("_path") or DEFAULT_CONFIG)
    data = copy.deepcopy(cfg)
    data.pop("_path", None)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, default_flow_style=None)
