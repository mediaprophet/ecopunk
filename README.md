# ecopunk

**Biosphere Content, Taxa & Study-Site Asset Repository**

**Copyright (c) 2026 Timothy Charles Holborn**  
**License:** Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)

`ecopunk` is a pure declarative biosphere content, taxonomic, geospatial study-site, and authored model-dossier repository covering the Australian East Coast & Snowy Mountains Corridor. It houses `.q42` knowledge vaults, Holographic 10D v2 `.10d` components, `.hmc` / `.emf` v4 packages, `.m64` / binary DEM rasters, `.vibe` VibeScript scene/specimen definitions, declarative JSON/YAML-LD catalogs, and model review dossiers.

All authoring, terrain/corridor generation, substrate packing, and native GPU runtime rendering engines live in their respective ecosystem repositories:
- **`hypermedia-production`** — Studio domain engines, 432-morphism catalog, and `.10d` / `.hmc` asset production
- **`synth` & Poet** — Interactive authoring, asset compilation, and inspection tools
- **`qualiaDB`** — Core database, `.q42` / `NQuin48` reasoning, `.m64` strata, `qualia-sim`, and `vibe` engine
- **`etalon`** — Native pure-Rust GPU runtime and WGSL shader stack

## Repository Contents

- **Root Manifest:** [`manifest.q42.yaml`](manifest.q42.yaml) (`yaml-ld-q42/v2`, 7-Layer Multi-Scale Hierarchy `L0`–`L6`)
- **Declarative Biosphere Catalogs (`data/catalogs/`):**
  - [`data/catalogs/east_coast_flora_305.json`](data/catalogs/east_coast_flora_305.json) — 305 East Coast flora taxa (plus overflow Rust catalog records preserved losslessly)
  - [`data/catalogs/east_coast_fauna_164.json`](data/catalogs/east_coast_fauna_164.json) — 164 East Coast fauna taxa (plus overflow Rust catalog records preserved losslessly)
  - [`data/catalogs/east_coast_study_sites.q42.yaml`](data/catalogs/east_coast_study_sites.q42.yaml) — 8 interconnected ecological study sites along the 26.5 km corridor, linked to `data/geospatial/talbingo_128x128_elev_mm.bin` and mapped across `L0`–`L6`
- **Geospatial & Ontologies (`data/`):** DEM rasters (`talbingo_128x128_elev_mm.bin`, `talbingo_64x64_elev_mm.bin`), sector terrain definitions, mineral/heliophysics data, and Turtle/Q42 ontologies
- **Taxon Entities & Studies (`entities/taxa/`, `assets/`):**
  - [`entities/taxa/corymbia-aparrerinja/`](entities/taxa/corymbia-aparrerinja/) & the [Corymbia aparrerinja studies](assets/models/corymbia-aparrerinja/README.md) (six procedural `.10d` model studies)
  - [`entities/taxa/wallabia-bicolor/swamp_wallaby_anatomical_r3.json`](entities/taxa/wallabia-bicolor/swamp_wallaby_anatomical_r3.json) — *Wallabia bicolor* anatomical review source (`r3`)
  - `assets/terrain/` & `assets/demo-rebuild-2026-10-29/` — Compiled `.10d`, `.m64`, `.q42`, and verification dossiers
- **VibeScript Definitions (`vibe/`):** Declarative specimen, corridor, and ecological `.vibe` scripts
