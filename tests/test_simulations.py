import numpy as np

from svetoch.sim import SIMULATIONS, load_simulation, run_simulation


def test_simulation_registry_keys():
    assert list(SIMULATIONS.keys()) == ["calc", "stage1", "stage2", "stage3", "stage4"]


def test_run_calc_simulation(capsys):
    result = run_simulation("calc")
    captured = capsys.readouterr().out
    assert result["executed"] == ["calc"]
    assert "63.2" in captured or "Xiaomi" in captured


def test_stage1_optical_channel_math():
    mod = load_simulation("stage1")
    patterns = mod.generate_test_patterns(size=32)
    assert "white" in patterns and "black" in patterns
    out_white = mod.optical_channel(patterns["white"])
    out_black = mod.optical_channel(patterns["black"])
    assert np.all(np.isfinite(out_white))
    assert float(np.mean(out_white)) > float(np.mean(out_black))


def test_stage2_dot_product_sign_and_range():
    mod = load_simulation("stage2")
    rng = np.random.default_rng(7)
    a = rng.uniform(0.0, 1.0, size=(8, 8))
    b = rng.uniform(0.0, 1.0, size=(8, 8))
    dot, _ = mod.optical_dot_product(a, b, add_noise=False)
    assert np.isfinite(dot)
    assert dot > 0.0
