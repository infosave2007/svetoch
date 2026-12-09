from svetoch.catalog import count_stages, discover_stages, load_devices
from svetoch.paths import get_app_dir, get_simulation_dir


def test_asset_paths_exist():
    app_dir = get_app_dir()
    sim_dir = get_simulation_dir()
    assert (app_dir / "index.html").is_file()
    assert (app_dir / "admin.html").is_file()
    assert (app_dir / "student.html").is_file()
    assert (sim_dir / "stage1_optical_channel.py").is_file()
    assert (sim_dir / "stage4_full_inference.py").is_file()


def test_discover_stages_completeness():
    app_dir = get_app_dir()
    sections = discover_stages(app_dir)
    assert len(sections) == 4
    total = count_stages(sections)
    assert total >= 101

    seen_js = set()
    for sec in sections:
        assert sec["name"]["en"]
        assert sec["name"]["ru"]
        assert len(sec["stages"]) > 0
        for st in sec["stages"]:
            assert st["name"]["en"]
            assert st["name"]["ru"]
            assert st["js_path"].startswith("/stages/")
            js_file = app_dir / st["js_path"].lstrip("/")
            assert js_file.is_file(), f"Missing stage JS file: {js_file}"
            seen_js.add(st["js_path"])
    assert len(seen_js) == total


def test_load_devices_contains_reference_profile():
    data = load_devices()
    assert data["default"] == "xiaomi_12lite"
    devices = data["devices"]
    assert len(devices) >= 10
    ref = devices["xiaomi_12lite"]
    assert ref["oled_pitch_um"] == 63.2
    assert ref["sensor_pitch_um"] == 0.8
    assert ref["recommended_dist_mm"] == 37.0
