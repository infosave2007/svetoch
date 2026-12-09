"""Path resolution for bundled or checkout Svetoch assets."""

from __future__ import annotations

import os
from pathlib import Path


def _package_root() -> Path:
    return Path(__file__).resolve().parent


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def get_app_dir() -> Path:
    """Return the path to the Svetoch web application directory."""
    bundled = _package_root() / "_app"
    if bundled.is_dir() and (bundled / "index.html").is_file():
        return bundled

    checkout = _repo_root() / "app"
    if checkout.is_dir() and (checkout / "index.html").is_file():
        return checkout

    raise FileNotFoundError(
        "Could not locate Svetoch web assets ('_app' in package or 'app/' in checkout)."
    )


def get_simulation_dir() -> Path:
    """Return the path to the pure-software NumPy simulation directory."""
    bundled = _package_root() / "_simulation"
    if bundled.is_dir() and (bundled / "stage1_optical_channel.py").is_file():
        return bundled

    checkout = _repo_root() / "simulation"
    if checkout.is_dir() and (checkout / "stage1_optical_channel.py").is_file():
        return checkout

    raise FileNotFoundError(
        "Could not locate Svetoch simulation scripts ('_simulation' in package or 'simulation/' in checkout)."
    )


def get_default_data_dir() -> Path:
    """Return the writable runtime directory for TLS certs and saved JSON logs."""
    override = os.environ.get("SVETOCH_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return Path.home() / ".svetoch"
