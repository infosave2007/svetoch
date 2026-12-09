"""Runner and loader for Svetoch pure-software optical simulations."""

from __future__ import annotations

import contextlib
import importlib.util
import runpy
import sys
from collections import OrderedDict
from pathlib import Path
from types import ModuleType
from typing import Any, Iterator

from .paths import get_simulation_dir

SIMULATIONS: "OrderedDict[str, dict[str, Any]]" = OrderedDict(
    [
        (
            "calc",
            {
                "filename": "xiaomi_12lite_llm_calc.py",
                "title": "Xiaomi 12 Lite Optical Parameter Budget",
                "description": "Pixel pitch, Talbot distance, effective d_model, throughput, and SNR budget.",
                "requires_numpy": False,
            },
        ),
        (
            "stage1",
            {
                "filename": "stage1_optical_channel.py",
                "title": "Stage 1: Optical Channel",
                "description": "OLED gamma -> mirror -> camera simulation: linearity, MTF contrast, SNR, resolution.",
                "requires_numpy": True,
            },
        ),
        (
            "stage2",
            {
                "filename": "stage2_dot_product.py",
                "title": "Stage 2: Optical Dot Product & MatVec",
                "description": "Optical dot product, MatVec correlation, and 3-frame interferometry.",
                "requires_numpy": True,
            },
        ),
        (
            "stage3",
            {
                "filename": "stage3_single_layer.py",
                "title": "Stage 3: Single Optical Neural Layer",
                "description": "256->64->10 classification layer computed digitally vs. optically.",
                "requires_numpy": True,
            },
        ),
        (
            "stage4",
            {
                "filename": "stage4_full_inference.py",
                "title": "Stage 4: Full Optical Transformer Inference",
                "description": "2-layer autoregressive transformer routed through the simulated optical channel.",
                "requires_numpy": True,
            },
        ),
    ]
)


@contextlib.contextmanager
def _simulation_sys_path(sim_dir: Path) -> Iterator[None]:
    sim_str = str(sim_dir)
    added = False
    if sim_str not in sys.path:
        sys.path.insert(0, sim_str)
        added = True
    try:
        yield
    finally:
        if added:
            try:
                sys.path.remove(sim_str)
            except ValueError:
                pass


def _resolve_script(name: str, sim_dir: Path | None = None) -> tuple[Path, dict[str, Any]]:
    if name not in SIMULATIONS:
        valid = ", ".join(SIMULATIONS.keys())
        raise KeyError(f"Unknown simulation '{name}'. Choose one of: {valid}")
    base = Path(sim_dir) if sim_dir is not None else get_simulation_dir()
    meta = SIMULATIONS[name]
    script_path = base / meta["filename"]
    if not script_path.is_file():
        raise FileNotFoundError(f"Simulation script not found: {script_path}")
    return script_path, meta


def load_simulation(name: str, sim_dir: Path | None = None) -> ModuleType:
    """Import a simulation module by short name (e.g. 'stage1', 'stage2')."""
    script_path, _ = _resolve_script(name, sim_dir=sim_dir)
    base = script_path.parent
    module_name = f"svetoch._sim_{script_path.stem}"
    with _simulation_sys_path(base):
        spec = importlib.util.spec_from_file_location(module_name, script_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Unable to load simulation module from {script_path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module


def run_simulation(name: str, sim_dir: Path | None = None) -> dict[str, Any]:
    """Execute one simulation (or 'all') as ``__main__``."""
    base = Path(sim_dir) if sim_dir is not None else get_simulation_dir()
    targets = list(SIMULATIONS.keys()) if name == "all" else [name]
    executed: list[str] = []

    with _simulation_sys_path(base):
        for target in targets:
            script_path, _ = _resolve_script(target, sim_dir=base)
            runpy.run_path(str(script_path), run_name="__main__")
            executed.append(target)

    return {"executed": executed, "sim_dir": str(base)}
