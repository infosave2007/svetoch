# Changelog

## 0.1.0 (2026-12-09)

- Initial PyPI release packaging the full Svetoch web experiment bench (`app/`) and pure-software NumPy simulations (`simulation/`).
- Added importable `svetoch` Python package (`svetoch.catalog`, `svetoch.sim`, `svetoch.server`, `svetoch.paths`, `svetoch.cli`).
- Added `svetoch` CLI with `serve`, `list`, `devices`, `sim`, and `info` subcommands.
- Added writable `data_dir` (`~/.svetoch` or `SVETOCH_DATA_DIR`) for runtime TLS certificates and saved JSON logs instead of writing inside the package directory.
- Added automated `pytest` suite and multi-OS GitHub Actions CI.
