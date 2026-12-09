"""Command-line interface for the Svetoch optical neural computer."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from . import __version__
from .catalog import count_stages, discover_stages, load_devices
from .paths import get_app_dir, get_default_data_dir, get_simulation_dir
from .server import run_server
from .sim import SIMULATIONS, run_simulation


def _configure_utf8_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="svetoch",
        description=(
            "Svetoch — Optical Neural Computer: smartphone OLED + mirror + front camera "
            "experiment server and pure-software NumPy optical simulations."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    p_info = sub.add_parser("info", help="Show resolved paths, counts, and package version.")
    p_info.add_argument("--json", action="store_true", help="Output as JSON.")

    p_list = sub.add_parser("list", help="List bundled optical experiments across all categories.")
    p_list.add_argument("--category", default=None, help="Filter by section id (e.g. 1_neural_networks).")
    p_list.add_argument("--lang", choices=["en", "ru"], default="en", help="Display language (default: en).")
    p_list.add_argument("--json", action="store_true", help="Output raw discovered sections as JSON.")

    p_dev = sub.add_parser("devices", help="List calibrated smartphone optical profiles.")
    p_dev.add_argument("--json", action="store_true", help="Output devices.json verbatim.")

    p_sim = sub.add_parser("sim", help="Run pure-software NumPy optical simulations.")
    p_sim.add_argument(
        "target",
        nargs="?",
        default=None,
        choices=[*SIMULATIONS.keys(), "all"],
        help="Simulation to run (calc, stage1, stage2, stage3, stage4, all).",
    )
    p_sim.add_argument("--list", action="store_true", help="List available simulation scripts.")

    p_serve = sub.add_parser("serve", help="Start the Svetoch HTTP/HTTPS experiment server.")
    p_serve.add_argument("--host", default="0.0.0.0", help="Bind address (default: 0.0.0.0).")
    p_serve.add_argument("--port", type=int, default=8443, help="TCP port (default: 8443).")
    p_serve.add_argument(
        "--data-dir",
        default=None,
        help="Directory for self-signed TLS certs and saved session JSON logs (default: ~/.svetoch).",
    )
    p_serve.add_argument("--no-tls", action="store_true", help="Serve plain HTTP instead of HTTPS.")
    p_serve.add_argument("--lang", choices=["ru", "en"], default="ru", help="Default UI language (default: ru).")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_utf8_streams()
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "info":
        app_dir = get_app_dir()
        sim_dir = get_simulation_dir()
        data_dir = get_default_data_dir()
        sections = discover_stages(app_dir)
        devices = load_devices(app_dir)
        payload = {
            "version": __version__,
            "app_dir": str(app_dir),
            "simulation_dir": str(sim_dir),
            "data_dir": str(data_dir),
            "sections": len(sections),
            "stages": count_stages(sections),
            "devices": len(devices.get("devices", {})),
            "simulations": list(SIMULATIONS.keys()),
        }
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print(f"svetoch {payload['version']}")
            print(f"  app_dir:        {payload['app_dir']}")
            print(f"  simulation_dir: {payload['simulation_dir']}")
            print(f"  data_dir:       {payload['data_dir']}")
            print(f"  sections:       {payload['sections']}")
            print(f"  stages:         {payload['stages']}")
            print(f"  devices:        {payload['devices']}")
            print(f"  simulations:    {', '.join(payload['simulations'])}")
        return 0

    if args.command == "list":
        sections = discover_stages()
        if args.category:
            sections = [s for s in sections if s["id"] == args.category]
        if args.json:
            print(json.dumps({"sections": sections}, indent=2, ensure_ascii=False))
            return 0
        lang = args.lang
        for sec in sections:
            sec_title = sec["name"].get(lang) or sec["name"].get("en") or sec["id"]
            print(f"[{sec['id']}] {sec_title} ({len(sec['stages'])})")
            for st in sec["stages"]:
                title = st["name"].get(lang) or st["name"].get("en") or st["token"]
                tag = " [mirrorless-ctrl]" if st.get("mirrorless") else ""
                print(f"  #{st['id']:>3d}  {title}{tag}")
        print(f"Total stages: {count_stages(sections)}")
        return 0

    if args.command == "devices":
        data = load_devices()
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
            return 0
        default_key = data.get("default")
        for key, prof in data.get("devices", {}).items():
            mark = " (default)" if key == default_key else ""
            print(
                f"{key:24s} {prof['name']:28s} "
                f"OLED={prof['oled_pitch_um']}um cam={prof['sensor_pitch_um']}um "
                f"d={prof['recommended_dist_mm']}mm{mark}"
            )
        return 0

    if args.command == "sim":
        if args.list or args.target is None:
            for key, meta in SIMULATIONS.items():
                print(f"{key:8s} {meta['filename']:28s} - {meta['title']}")
            return 0
        run_simulation(args.target)
        return 0

    if args.command == "serve":
        run_server(
            host=args.host,
            port=args.port,
            data_dir=args.data_dir,
            use_https=not args.no_tls,
            default_lang=args.lang,
        )
        return 0

    parser.error(f"Unhandled command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
