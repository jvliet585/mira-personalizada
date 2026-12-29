"""Built-in Valorant / OP.GG crosshair presets and user preset persistence."""

import json
import os
import sys
from typing import Dict, List


DEFAULT_PRESETS: List[Dict[str, str]] = [
    {
        "name": "TenZ (Cian Compacta)",
        "code": "0;s;1;P;c;5;o;0;0l;4;0o;0;0a;1;0f;0;1b;0",
    },
    {
        "name": "Demon1 (Blanca Contorno)",
        "code": "0;p;0;s;1;P;o;1;f;0;0t;1;0l;3;0o;2;0a;1;0f;0;1b;0",
    },
    {
        "name": "aspas (Blanca Limpia)",
        "code": "0;P;h;0;0l;4;0o;0;0a;1;0f;0;1b;0",
    },
    {
        "name": "yay (Punto Preciso)",
        "code": "0;s;1;P;o;1;d;1;z;1;0b;0;1b;0",
    },
    {
        "name": "ScreaM (Punto Cian)",
        "code": "0;s;1;P;c;5;o;1;d;1;f;0;0t;6;0l;0;0a;1;0f;0;1b;0",
    },
    {
        "name": "Cruz Clásica Verde",
        "code": "0;P;c;1;h;1;o;1;t;1;0t;2;0l;6;0o;3;0a;1;1b;0",
    },
    {
        "name": "Cruz + Punto Rojo",
        "code": "0;P;c;7;h;1;o;1;t;1;d;1;z;2;0t;1;0l;4;0o;3;0a;1;1b;0",
    },
]


def get_app_dir() -> str:
    """Return directory of the running executable or script."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_presets_path() -> str:
    return os.path.join(get_app_dir(), "presets.json")


def load_presets() -> List[Dict[str, str]]:
    path = get_presets_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and all(
                isinstance(item, dict) and "name" in item and "code" in item
                for item in data
            ):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    save_presets(DEFAULT_PRESETS)
    return list(DEFAULT_PRESETS)


def save_presets(presets: List[Dict[str, str]]) -> None:
    path = get_presets_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(presets, f, indent=2, ensure_ascii=False)
    except OSError:
        pass
