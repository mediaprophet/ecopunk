# Ecopunk Canonical Permissive-Commons Matter-64 & Spectral Hero Material Library

**Copyright (c) 2026 Timothy Charles Holborn**  
**License:** Attribution-NonCommercial-NoDerivatives 4.0 International (`CC BY-NC-ND 4.0`) aligned with `mediaprophet/license` Two-Pathway finite-recoupment commercial licensing (`PC-PAYDOWN-1.0`, `$0` offline for natural persons and non-commercial civics, `perpetual_fees_prohibited: true`).

---

## Overview

This directory delivers the **WP-SOTA-19 Phase 1** canonical, UTF-8, physically calibrated **Matter-64 (`.m64`) & Full-Spectrum Electromagnetic (`.emf`) Hero Material Library** for the Ecopunk / QualiaDB / Etalon ecosystem.

Every material record is authored directly against the frozen cross-agent binary contracts in [`V1.9-V1.3-RECONCILIATION-BRIDGE.md`](../../WIP/docs/V1.9-V1.3-RECONCILIATION-BRIDGE.md) and [`etalon/crates/etalon-render/src/spectral/matter64_emf.rs`](../../etalon/crates/etalon-render/src/spectral/matter64_emf.rs):

- **`Matter64Record`** (`#[repr(C, align(64))]`, 64 bytes): 15 floating-point constitutive, elastic, acoustic, moisture, dielectric, and thermodynamic fields + 1 `biochemical_marker_id: u32`.
- **`SpectralOpticalBands` (`BROADBAND_SOLAR_THERMAL`, profile ID `0`)**: exact 8-band optical partition (`UV 0.28–0.38 µm`, `Vis-B 0.38–0.49 µm`, `Vis-G 0.49–0.58 µm`, `Vis-R 0.58–0.78 µm`, `NIR 0.78–1.40 µm`, `SWIR 1.40–2.50 µm`, `MWIR 3.00–5.00 µm`, `LWIR 8.00–14.00 µm`) enforcing:
  1. Per-band energy conservation: $|\rho_b + \tau_b + \alpha_b - 1.0| < 10^{-5}$ for all $b \in \{0,\dots,7\}$.
  2. Kirchhoff radiative-thermal parity: $|\varepsilon_{\text{LWIR}} - \alpha_7| \le 10^{-4}$.
  3. Emergent visible reflectance `[rho_band[3], rho_band[2], rho_band[1]]` with **zero** legacy HEX/sRGB fallback.
  4. Optical real refractive index $n(\lambda) \ge 1.0$ preserved independently of static DC permittivity $\varepsilon_r$ (e.g., freshwater $n = 1.333$ vs $\varepsilon_r = 80.1$).
- **`MAT5` Extended Optical BSDF Layers & `qualia.material_dag/v1` Procedural DAG Recipes**: calibrated clearcoat, dual-lobe subsurface scattering, Charlie velvet/botanical sheen, GGX anisotropy, Beer-Lambert transmission, Airy thin-film iridescence, POM micro-detail height scales, and resolution-independent SVT cook recipes (`H0:512` through `H5:16384`).

## Layout

- [`hero_materials_m64_spectral.q42.yaml`](hero_materials_m64_spectral.q42.yaml) — unified `yaml-ld-q42/v2` master catalog containing all **32 calibrated hero materials**.
- `families/*.json` — deterministic JSON-LD per-family partitions verified for exact parity with the master YAML catalog:
  1. [`families/barks.json`](families/barks.json) (4 materials)
  2. [`families/lithology_stone.json`](families/lithology_stone.json) (5 materials)
  3. [`families/litter_soil.json`](families/litter_soil.json) (4 materials)
  4. [`families/foliage_flora.json`](families/foliage_flora.json) (4 materials)
  5. [`families/water_ice.json`](families/water_ice.json) (3 materials)
  6. [`families/timber_natural_fibers.json`](families/timber_natural_fibers.json) (4 materials)
  7. [`families/architectural_glass_metals.json`](families/architectural_glass_metals.json) (8 materials)
- [`../vertical_slice/phase3_reference_vertical_slice.q42.yaml`](../vertical_slice/phase3_reference_vertical_slice.q42.yaml) — canonical **Phase 3 Reference Vertical Slice** (`STEP` Characterized Place) pairing a multi-cohort *Eucalyptus viminalis* `STEM-E` Characterized Form (`EI ∝ r^4` + `CorrelatedWindField` + `.qac` aero-acoustic rustle) with the Black vs. White solar-heated & wind-cooled `EngineeredTwin` benchmark.

## Commons Maturity Governance (`M0–M3`)

All 32 materials carry honest `CommonsMaturityTier` annotations obeying the fail-closed `M2`/`M3` gate:

- **16 materials at `M2` (`M2PhysicsAndPhenomenonCoupled`)**: backed by published empirical scientific/engineering references (NIST, Incropera & DeWitt, USGS `splib07b`, CSIRO/AS 1720.1, Hale & Querry, PROSPECT-D, Rubin, Palik, ASHRAE) and/or accepted `WP-SOTA-12B` `etalon-render` physics presets (`attested_solely_by_probabilistic_agent: false`, `uses_legacy_hex_color_fallback: false`).
- **16 materials at `M1` (`M1StructurallyAndCohortParameterized`)**: heterogeneous biological/ecological composite parameterizations synthesized from literature priors awaiting site-specific Cotter Bend / Snowy Mountains field spectrometry and human specialist review (`attested_solely_by_probabilistic_agent: true`).
- **0 materials at `M3`**: `M3` (`M3SpecialistAndCommunityAttestedBenchmark`) is reserved until human specialist and community field attestation of the compiled `.hmc` Chronicles is recorded.

## Fail-Closed Validation

Run the fail-closed validator and built-in adversarial self-test suite from the repository root:

```bash
python3 scripts/validate_hero_materials.py --self-test
```
