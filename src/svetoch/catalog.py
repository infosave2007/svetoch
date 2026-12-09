"""Discovery helpers for Svetoch stages and calibrated device profiles."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .paths import get_app_dir

SECTION_TITLES: dict[str, dict[str, str]] = {
    "1_neural_networks": {
        "ru": "Нейронные сети и Трансформеры",
        "en": "Neural Networks & Transformers",
    },
    "2_wave_physics": {
        "ru": "Волновая физика и Основания",
        "en": "Wave Physics & Foundations",
    },
    "3_quantum": {
        "ru": "Квантовые вентили и Вычисления",
        "en": "Quantum Gates & Computing",
    },
    "4_algorithms": {
        "ru": "Математические алгоритмы",
        "en": "Mathematical Algorithms & Applications",
    },
}

_STAGE_RE = re.compile(r"stage(\d+)_(.+)\.js$")
_NUM_RE = re.compile(r"\d+")


def _read_json_utf8(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def discover_stages(app_dir: Path | None = None) -> list[dict[str, Any]]:
    """Discover all experiment categories and stage modules under ``stages/``."""
    base = Path(app_dir) if app_dir is not None else get_app_dir()
    stages_dir = base / "stages"
    sections: list[dict[str, Any]] = []

    if not stages_dir.is_dir():
        return sections

    category_dirs = sorted(
        d.name
        for d in stages_dir.iterdir()
        if d.is_dir() and not d.name.startswith(".") and not d.name.startswith("__")
    )

    for cat in category_dirs:
        cat_path = stages_dir / cat
        cat_stages: list[dict[str, Any]] = []

        info_file = cat_path / "info.json"
        section_title: dict[str, str] | None = None
        if info_file.is_file():
            try:
                loaded = _read_json_utf8(info_file)
                if isinstance(loaded, dict):
                    section_title = loaded
            except (OSError, ValueError):
                section_title = None

        if not section_title:
            section_title = SECTION_TITLES.get(cat, {"ru": cat, "en": cat})

        js_files = sorted(
            cat_path.glob("stage*.js"),
            key=lambda p: int(m.group()) if (m := _NUM_RE.search(p.name)) else 0,
        )
        for js_file in js_files:
            match = _STAGE_RE.search(js_file.name)
            if not match:
                continue
            s_id = int(match.group(1))
            s_token = match.group(2)
            json_file = cat_path / f"stage{s_id}_{s_token}.json"
            trans: dict[str, Any] = {
                "ru": {"name": f"Этап {s_id}", "description": ""},
                "en": {"name": f"Stage {s_id}", "description": ""},
            }
            if json_file.is_file():
                try:
                    loaded_trans = _read_json_utf8(json_file)
                    if isinstance(loaded_trans, dict):
                        trans = loaded_trans
                except (OSError, ValueError):
                    pass

            ru_block = trans.get("ru") or {}
            en_block = trans.get("en") or {}
            cat_stages.append(
                {
                    "id": s_id,
                    "token": s_token,
                    "name": {
                        "ru": ru_block.get("name", f"Этап {s_id}"),
                        "en": en_block.get("name", f"Stage {s_id}"),
                    },
                    "description": {
                        "ru": ru_block.get("description", ""),
                        "en": en_block.get("description", ""),
                    },
                    "description_all": {
                        "ru": ru_block.get("description_all", ""),
                        "en": en_block.get("description_all", ""),
                    },
                    "mirrorless": bool(trans.get("mirrorless", False)),
                    "js_path": f"/stages/{cat}/{js_file.name}",
                }
            )

        sections.append(
            {
                "id": cat,
                "name": section_title,
                "stages": cat_stages,
            }
        )

    return sections


def count_stages(sections: list[dict[str, Any]]) -> int:
    """Count total stages across discovered sections."""
    return sum(len(sec.get("stages", [])) for sec in sections)


def load_devices(app_dir: Path | None = None) -> dict[str, Any]:
    """Load calibrated phone profiles from ``devices.json``."""
    base = Path(app_dir) if app_dir is not None else get_app_dir()
    devices_file = base / "devices.json"
    if not devices_file.is_file():
        raise FileNotFoundError(f"Missing device calibration file: {devices_file}")
    return _read_json_utf8(devices_file)
