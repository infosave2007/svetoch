import json
import os
import pathlib
import subprocess
import sys

import pytest

from svetoch import __version__
from svetoch.cli import main


def test_cli_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_cli_info_and_list_and_devices(capsys):
    assert main(["info", "--json"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["version"] == __version__
    assert info["stages"] >= 101
    assert info["sections"] == 4

    assert main(["list", "--category", "1_neural_networks", "--lang", "en"]) == 0
    out_list = capsys.readouterr().out
    assert "Neural Networks" in out_list

    assert main(["devices", "--json"]) == 0
    devs = json.loads(capsys.readouterr().out)
    assert "xiaomi_12lite" in devs["devices"]


def test_cli_sim_list_and_calc(capsys):
    assert main(["sim", "--list"]) == 0
    out = capsys.readouterr().out
    assert "stage1" in out and "stage4" in out

    assert main(["sim", "calc"]) == 0
    calc_out = capsys.readouterr().out
    assert len(calc_out) > 200


def test_module_invocation():
    src_dir = str(pathlib.Path(__file__).resolve().parents[1] / "src")
    env = dict(os.environ)
    env["PYTHONPATH"] = src_dir + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    proc = subprocess.run(
        [sys.executable, "-m", "svetoch", "--version"],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    assert __version__ in proc.stdout
