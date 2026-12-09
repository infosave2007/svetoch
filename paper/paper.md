---
title: 'Svetoch: An Open-Source Optical Neural Computing Bench for Commodity Smartphones'
tags:
  - Python
  - JavaScript
  - optical computing
  - photonic neural networks
  - analog computing
  - physics education
  - smartphone optics
authors:
  - name: Oleg Yuryevich Kirichenko
    orcid: 0009-0001-1036-3265
    affiliation: 1
affiliations:
  - name: Independent Researcher
    index: 1
date: 09 December 2026
bibliography: paper.bib
---

# Summary

`Svetoch` is an open-source hardware-in-the-loop optical computing bench and matching numerical validation suite that turns an unmodified consumer OLED smartphone, an everyday flat mirror, and the phone's front camera into a programmable analog matrix engine (`pip install svetoch`). By displaying encoded operands on the organic light-emitting diode (OLED) matrix and collecting the mirror-reflected beam on the front camera sensor, `Svetoch` physically exploits photon integration across camera pixels over an exposure window to evaluate multiply--accumulate primitives in light [@Kirichenko2026OpticaOpen; @Kirichenko2026ZenodoI].

The software ships two tightly coupled layers inside one lightweight distribution (`numpy>=1.21` core dependency, standard-library HTTPS control plane): (1) a self-hosted three-role web laboratory containing **102 modular experiments** across neural networks and Transformers, wave optics, classical quantum-gate analogies, and mathematical algorithms; and (2) a pure-software NumPy [@Harris2020] simulation twin (`svetoch sim`) modeling OLED gamma emission, mirror reflectivity, Talbot diffraction geometry, shot/readout noise, and full optical inference for offline development and continuous integration.

# Statement of need

Photonic computing and optical neural networks [@Wetzstein2020; @Lin2018] offer inherent parallelism for linear algebra, yet hands-on experimentation in optical computing has historically remained restricted to laboratories equipped with stabilized lasers, spatial light modulators (SLMs), custom 3D-printed diffractive masks, or silicon photonic chips [@Shen2017]. At the same time, students, educators, and independent researchers who want to explore analog optical matrix multiplication, modulation transfer functions, Talbot self-imaging, or thermo-optical refraction rarely have accessible, reproducible tooling that runs on hardware they already own—and includes explicit falsification controls proving that measured correlations originate in the optical channel rather than hidden digital processing.

`Svetoch` fills this gap by lowering the hardware barrier from specialized optical tables to a smartphone placed screen-down roughly $22\text{--}38\,\mathrm{mm}$ above a common flat mirror (\autoref{fig:schematic}), while pairing every on-device experiment with explicit numerical thresholds, bilingual documentation (English and Russian), JSON run archival, and a pure-software NumPy digital twin.

![The OLED–mirror–front-camera optical channel evaluated by Svetoch. Brightness patterns emitted by the phone's OLED screen reflect across an air gap off an everyday flat mirror into the front-facing CMOS sensor, where photon integration physically sums overlapping optical channels.\label{fig:schematic}](fig01_device_schematic.png)

# State of the field

Existing open-source optics and photonics packages largely address orthogonal layers of the stack. General-purpose electromagnetic wave solvers such as `Meep` [@Oskooi2010] provide high-accuracy finite-difference time-domain (FDTD) simulation on workstations and clusters rather than closed-loop physical hardware orchestration. Machine-learning-oriented optical research codebases accompanying diffractive deep neural networks [@Lin2018] or coherent nanophotonic interferometers [@Shen2017] typically implement fixed-purpose simulation notebooks or vendor-locked SLM/laser bench scripts tied to proprietary lab instruments.

Contributing `Svetoch` as a patch to an FDTD simulator or an academic SLM driver would not preserve its defining requirement: zero-cost portability across consumer phones without compiled C++ extensions or benchtop drivers. To our knowledge, no existing open-source package turns a standard OLED smartphone + flat mirror into a calibrated, 102-stage, multi-device web-controlled optical computer with built-in mirror-less controls, a read-only classroom viewer, and a matching CLI NumPy verification suite [@Harris2020].

# Software design

`Svetoch` is engineered for zero-build portability in the field and clean packaging in standard Python environments:

1. **Three-Role HTTPS Control Plane (`svetoch.server`):** Because mobile browsers require a secure context (`HTTPS`) to expose `getUserMedia` camera streams and Wake Lock / fullscreen APIs, the server generates an X.509 self-signed certificate via OpenSSL and coordinates three browser endpoints on a single port (`8443`) using plain HTTP polling (avoiding WebSocket fragility across campus/home Wi-Fi):
   - **Phone (`/`)**: Renders calibrated edge-to-edge OLED patterns in mandatory fullscreen, captures front-camera frames, executes active JavaScript stages, and streams telemetry;
   - **Admin (`/admin`)**: Selects stages or families, triggers Start/Stop runs, monitors live logs and metrics, and downloads session results;
   - **Student (`/student`)**: Provides a read-only classroom view mirroring live screen patterns, stage explanations, progress, and pass/fail tables without granting control permissions.
   When installed from PyPI, certificates and saved session JSON logs (`nvg_poc_v3_*.json`) are written to a user-writable state directory (`~/.svetoch` or `SVETOCH_DATA_DIR`) rather than inside read-only `site-packages`, with strict path-containment checks on all static and download routes.
2. **Auto-Discovered Bilingual Experiment Plugins (`svetoch.catalog`):** Experiments reside as self-contained ES modules under `app/stages/<category>/stage<id>_<token>.js` paired with bilingual `<token>.json` metadata (`en`/`ru`). The server dynamically discovers all four families (**23** Neural Networks & Transformers, **29** Wave Physics & Foundations, **24** Classical Wave-Optical Quantum Gate Analogies, and **26** Mathematical Algorithms; **102 stages total**), so adding an experiment requires only dropping a `.js`/`.json` pair with zero registration boilerplate.
3. **Hardware Calibration & Falsification Controls:** `app/devices.json` ships optical geometry profiles for **16 smartphones** (Xiaomi, Apple iPhone, Samsung Galaxy, Google Pixel, Honor, and Oukitel), recording OLED pixel pitch ($\mu\mathrm{m}$), front-camera sensor pitch ($\mu\mathrm{m}$), and Talbot-scaled recommended mirror gaps ($22.4\text{--}38.0\,\mathrm{mm}$). Dedicated mirror-less control stages disable the mirror reflection loop to demonstrate physical signal collapse (\autoref{fig:control}; dynamic range collapsing from $1.42$ to $1.000$ and contrast dropping by $\sim 4000\times$ on reference hardware [@Kirichenko2026ZenodoI]).
4. **Pure-Software NumPy Digital Twin & CLI (`svetoch.sim`, `svetoch.cli`):** The `simulation/` package—exposed via `svetoch sim {calc,stage1,stage2,stage3,stage4,all}`—implements OLED gamma nonlinearity, air-gap attenuation, camera full-well shot/read noise, 3-frame optical dot products, a $256 \to 64 \to 10$ optical layer benchmark, and a two-layer autoregressive Transformer routed through the simulated optical channel.

![Falsification control comparing reference Xiaomi 12 Lite optical metrics with the flat mirror in place versus an open-room mirror-less control (log scale). Removing the mirror collapses dynamic range ($1.42 \to 1.000$) and reduces stripe contrast by roughly $4000\times$, verifying that measured linear-algebra signals arise physically in light.\label{fig:control}](fig05_control.png)

# Research impact statement

`Svetoch` provides both realized research artifacts and immediate educational/benchmarking value:

- **Published Scholarly Record:** The hardware protocol, physical characterization ($R^2 = 0.96$ linearity, $8.2$-bit channel SNR, and digital/optical layer agreement within $1\%$ on Xiaomi 12 Lite hardware), thermo-optical convection layer, and camera-in-the-loop diffractive training are documented across an Optica Open preprint [@Kirichenko2026OpticaOpen] and six Zenodo monographs [@Kirichenko2026ZenodoI], backed by citable software metadata (`CITATION.cff`, ORCID [`0009-0001-1036-3265`](https://orcid.org/0009-0001-1036-3265), and Zenodo Software DOI [`10.5281/zenodo.25017437`](https://doi.org/10.5281/zenodo.25017437) [@Kirichenko2026SvetochSW]).
- **Packaged Reproducibility & Engineering Adoption:** `Svetoch` is published on PyPI (`svetoch`) with multi-platform CI testing Linux (`ubuntu-latest`, Python `3.10--3.13`), macOS, and Windows, including isolated wheel verification outside the source tree. On GitHub, the repository has already attracted organic developer engagement ($14$ stars at submission) alongside engineering discussion of its smartphone hardware protocol.
- **Classroom & Self-Contained Reproduction:** The read-only `/student` interface, bilingual `en`/`ru` stage descriptions, explicit pass thresholds, and offline NumPy twin enable university optics labs, workshops, and independent researchers to run repeatable optical computing demonstrations in minutes.

# AI usage disclosure

In accordance with the JOSS AI usage policy, generative AI coding assistants (Anthropic Claude and Google Gemini / Antigravity) were used during development to assist with Python packaging (`pyproject.toml`, `hatchling` asset bundling), refactoring the `svetoch` CLI and per-instance server state isolation, scaffolding `pytest` suites and multi-OS GitHub Actions workflows, bilingual documentation copy-editing, and drafting/formatting this `paper.md` manuscript. The human author conceived the OLED--mirror--camera computational architecture, designed all 102 optical and physics experiments, conducted the physical smartphone hardware measurements and mirror-less falsification controls, verified the NumPy simulation mathematics, and personally reviewed, edited, tested, and assumes full responsibility for all code, data, and text in this repository and manuscript.

# Acknowledgements

The author thanks the NumPy community [@Harris2020] for foundational scientific array primitives and the broader open-hardware and computational-optics communities for feedback on smartphone optical experiments.

# References
