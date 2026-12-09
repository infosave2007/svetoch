"""Svetoch — Optical Neural Computer.

Turn a smartphone OLED screen, an everyday mirror, and the front camera
into a working optical neural computation bench, with pure-software NumPy
validation models.
"""

from .catalog import SECTION_TITLES, count_stages, discover_stages, load_devices
from .paths import get_app_dir, get_default_data_dir, get_simulation_dir
from .server import create_initial_state, create_server, generate_cert, run_server
from .sim import SIMULATIONS, load_simulation, run_simulation

__version__ = "0.1.1"

__all__ = [
    "__version__",
    "SECTION_TITLES",
    "SIMULATIONS",
    "count_stages",
    "create_initial_state",
    "create_server",
    "discover_stages",
    "generate_cert",
    "get_app_dir",
    "get_default_data_dir",
    "get_simulation_dir",
    "load_devices",
    "load_simulation",
    "run_server",
    "run_simulation",
]
