# Contributing to Svetoch

Thank you for your interest in contributing to **Svetoch**! Contributions of new optical experiments, smartphone hardware calibration profiles, simulation improvements, bug fixes, and documentation are warmly welcomed.

## Reporting Bugs and Requesting Features

- Open an issue at <https://github.com/infosave2007/svetoch/issues>.
- For hardware experiment reports, please include your phone model, browser version, estimated phone-to-mirror gap (`mm`), and the JSON output downloaded from `/admin`.

## Development Setup

```bash
git clone https://github.com/infosave2007/svetoch.git
cd svetoch
pip install -e ".[dev]"
pytest -v
```

Please make sure all tests pass before opening a pull request:

```bash
pytest -v
```

## Adding a New Optical Experiment

Experiments are discovered dynamically by scanning `app/stages/<category>/`:

1. Create `stage<N>_<token>.js` inside the appropriate category folder (`1_neural_networks`, `2_wave_physics`, `3_quantum`, or `4_algorithms`).
2. Create a matching bilingual metadata file `stage<N>_<token>.json` with `en` and `ru` `name` and `description` fields.
3. Verify discovery and syntax locally:
   ```bash
   svetoch list
   pytest -v
   ```

## Adding a Smartphone Calibration Profile

To add a calibrated profile for another OLED smartphone, add an entry to `app/devices.json`:

- `name`: Display name shown in the UI selector.
- `oled_pitch_um`: Display pixel pitch in micrometers (`~ 25400 / PPI`).
- `sensor_pitch_um`: Front-camera sensor pixel size in micrometers.
- `recommended_dist_mm`: Recommended initial mirror gap in millimeters.

## Pull Request Checklist

- All `pytest` tests pass (`pytest -v`).
- All file I/O uses explicit `encoding="utf-8"`.
- Changes adhere to the Apache-2.0 license (see `LICENSE` and `NOTICE`).
