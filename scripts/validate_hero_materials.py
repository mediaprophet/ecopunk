#!/usr/bin/env python3
"""Fail-Closed Validator & Adversarial Self-Test for WP-SOTA-19 Phase 1 Ecopunk Slice.

Validates:
  1. materials/hero_materials_m64_spectral.q42.yaml (>= 30 materials; 32 canonical slugs)
  2. materials/families/*.json exact parity with the master YAML catalog
  3. All 16 Matter64Record fields (matching etalon-render::spectral::matter64_emf::Matter64Record::validate)
  4. 8-band BROADBAND_SOLAR_THERMAL spectral conservation |rho + tau + alpha - 1.0| < 1e-5
     and Kirchhoff parity |eps_lwir - alpha_7| <= 1e-4
  5. MAT5 optical layer bounds and qualia.material_dag/v1 DAG acyclicity & op validity
  6. M0-M3 CommonsMaturityTier fail-closed gate (no AI self-attestation or HEX fallback for M2/M3)
  7. mediaprophet/license PC-PAYDOWN-1.0 ODRL metadata across all artifacts
  8. Anti-dissociative, human-rights, and non-weaponized vocabulary firewall
  9. vertical_slice/phase3_reference_vertical_slice.q42.yaml cross-references, EI proportional to r^4
     cohorts, multi-scale meronymy (10^2 m -> 10^-3 m -> 10^-6 m), CorrelatedWindField -> .qac
     transduction, and Black vs. White EngineeredTwin solar-wind benchmark invariants

Copyright (c) 2026 Timothy Charles Holborn.
License: Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0).
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover - fail closed if PyYAML missing
    sys.stderr.write(f"FAIL-CLOSED: PyYAML is required to parse .q42.yaml files: {exc}\n")
    sys.exit(2)

try:
    import rdflib
except ImportError:  # pragma: no cover
    rdflib = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parent.parent
MASTER_CATALOG_PATH = REPO_ROOT / "materials" / "hero_materials_m64_spectral.q42.yaml"
FAMILIES_DIR = REPO_ROOT / "materials" / "families"
MATERIALS_README_PATH = REPO_ROOT / "materials" / "README.md"
VERTICAL_SLICE_PATH = REPO_ROOT / "vertical_slice" / "phase3_reference_vertical_slice.q42.yaml"
HERO_MATERIALS_N3_PATH = REPO_ROOT / "materials" / "hero_materials_v19.n3"
VERTICAL_SLICE_N3_PATH = REPO_ROOT / "vertical_slice" / "phase3_vertical_slice_v19.n3"
DAG_QAC_PROFILES_PATH = REPO_ROOT / "materials" / "procedural_dag_and_qac_profiles.q42.yaml"

MIN_HERO_MATERIALS = 30
SPECTRAL_CONSERVATION_TOL = 1.0e-5
KIRCHHOFF_PARITY_TOL = 1.0e-4
AM15_SOLAR_1000_W_M2 = (50.0, 140.0, 130.0, 200.0, 320.0, 160.0, 0.0, 0.0)

REQUIRED_MATERIAL_SLUGS = frozenset(
    {
        # Barks (4)
        "eucalyptus_viminalis_ribbed_bark",
        "eucalyptus_camaldulensis_smooth_bark",
        "casuarina_cunninghamiana_fissured_bark",
        "acacia_melanoxylon_dark_bark",
        # Lithology / Stone (5)
        "cotter_granodiorite_weathered",
        "sydney_hawkesbury_sandstone",
        "columnar_basalt_dark",
        "river_quartzite_cobble",
        "wet_riverbed_silt_clay",
        # Litter & Soil (4)
        "eucalypt_dry_leaf_litter",
        "damp_riparian_humus",
        "moss_covered_bark_cushion",
        "fine_alluvial_sand",
        # Foliage & Flora (4)
        "eucalyptus_glaucous_leaf_saponin",
        "casuarina_cladode_needles",
        "riparian_sedge_blade",
        "submerged_macrophyte_frond",
        # Water & Ice (3)
        "clear_freshwater_river",
        "turbid_flood_water",
        "shallow_riparian_film",
        # Timber & Natural Fibers (4)
        "seasoned_ironbark_timber",
        "weathered_driftwood_grey",
        "unbleached_hemp_canvas",
        "raw_merino_wool_felt",
        # Architectural / Vehicle / Glass & Metals (8)
        "carbon_black_enamel_panel",
        "titanium_white_enamel_panel",
        "brushed_marine_aluminium",
        "oxidized_weathered_copper",
        "clear_soda_lime_glass",
        "low_iron_optical_glass",
        "dark_anodized_steel",
        "terracotta_fired_clay",
    }
)

NATURAL_ONLY_FAMILIES = frozenset(
    {"barks", "lithology_stone", "litter_soil", "foliage_flora", "water_ice"}
)

SUPPORTED_DAG_OPS = frozenset(
    {
        "uniform",
        "uniform_color",
        "input_bitmap",
        "bitmap",
        "noise_perlin",
        "perlin",
        "fbm",
        "noise_voronoi",
        "voronoi",
        "cells",
        "brick",
        "bricks",
        "checker",
        "blend",
        "levels",
        "hsl",
        "blur",
        "directional_blur",
        "warp",
        "directional_warp",
        "gradient_map",
        "grayscale",
        "grayscale_conversion",
        "normal",
        "channels_shuffle",
        "output",
        "dot",
    }
)

VALID_MATURITY_TIERS = frozenset({"M0", "M1", "M2", "M3"})

# Prohibited vocabulary patterns constructed programmatically to enforce v1.9 nomenclature &
# non-weaponized language across all authored materials, vertical-slice, and docs files.
PROHIBITED_VOCAB_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("prohibited-governance-term", re.compile(r"\b(?:self-)?sov" + r"ereign\w*", re.IGNORECASE)),
    ("legacy-3d-asset", re.compile(r"\b3d\s+ass" + r"et\b", re.IGNORECASE)),
    ("legacy-3d-scene", re.compile(r"\b3d\s+sce" + r"ne\b", re.IGNORECASE)),
    ("legacy-living-world", re.compile(r"\bliving\s+wo" + r"rld\b", re.IGNORECASE)),
    ("legacy-living-form", re.compile(r"\bliving\s+fo" + r"rm\b", re.IGNORECASE)),
    ("legacy-trueform", re.compile(r"\btrue" + r"form\b", re.IGNORECASE)),
    ("prohibited-owl-sameas", re.compile(r"owl:same" + r"As", re.IGNORECASE)),
    ("prohibited-owl-thing", re.compile(r"owl:Th" + r"ing\b", re.IGNORECASE)),
    ("legacy-digital-twin", re.compile(r"\bdigital\s+tw" + r"in\b", re.IGNORECASE)),
    ("weaponized-kill-switch", re.compile(r"\bkill[-\s]swi" + r"tch\b", re.IGNORECASE)),
    ("weaponized-blast-radius", re.compile(r"\bblast\s+rad" + r"ius\b", re.IGNORECASE)),
    ("weaponized-zombie-process", re.compile(r"\bzombie\s+pro" + r"cess\b", re.IGNORECASE)),
    ("weaponized-payload", re.compile(r"\bpay" + r"load\b", re.IGNORECASE)),
    ("weaponized-viral", re.compile(r"\bvi" + r"ral\b", re.IGNORECASE)),
)


def _is_finite_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val))


def _is_u32(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and 0 <= val <= 0xFFFF_FFFF


def validate_odrl(odrl: Any, ctx: str, errors: list[str]) -> None:
    if not isinstance(odrl, dict):
        errors.append(f"{ctx}: missing or non-mapping licensing_odrl")
        return
    if odrl.get("licence_class") != "PC-PAYDOWN-1.0":
        errors.append(f"{ctx}: licensing_odrl.licence_class must be 'PC-PAYDOWN-1.0'")
    if odrl.get("perpetual_fees_prohibited") is not True:
        errors.append(f"{ctx}: licensing_odrl.perpetual_fees_prohibited must be true")
    if odrl.get("free_for_natural_persons") is not True:
        errors.append(f"{ctx}: licensing_odrl.free_for_natural_persons must be true")
    policy_iri = odrl.get("odrl:Policy") or odrl.get("odrl_policy_iri")
    if not isinstance(policy_iri, str) or not policy_iri.startswith("https://"):
        errors.append(f"{ctx}: licensing_odrl missing valid odrl:Policy HTTPS IRI")
    attr = odrl.get("prov:wasAttributedTo")
    if not isinstance(attr, str) or not attr.strip():
        errors.append(f"{ctx}: licensing_odrl missing prov:wasAttributedTo")


def validate_maturity_block(maturity: Any, ctx: str, errors: list[str]) -> None:
    if not isinstance(maturity, dict):
        errors.append(f"{ctx}: missing commons_maturity block")
        return
    tier = maturity.get("maturity_tier")
    if tier not in VALID_MATURITY_TIERS:
        errors.append(f"{ctx}: invalid maturity_tier '{tier}' (expected one of M0..M3)")
        return
    ai_only = maturity.get("attested_solely_by_probabilistic_agent")
    hex_fallback = maturity.get("uses_legacy_hex_color_fallback")
    if not isinstance(ai_only, bool):
        errors.append(f"{ctx}: attested_solely_by_probabilistic_agent must be bool")
    if not isinstance(hex_fallback, bool):
        errors.append(f"{ctx}: uses_legacy_hex_color_fallback must be bool")
    citations = maturity.get("empirical_citations")
    if tier in ("M2", "M3"):
        if ai_only is True:
            errors.append(
                f"{ctx}: FAIL-CLOSED M2/M3 maturity gate violation: attested_solely_by_probabilistic_agent is true"
            )
        if hex_fallback is True:
            errors.append(
                f"{ctx}: FAIL-CLOSED M2/M3 maturity gate violation: uses_legacy_hex_color_fallback is true"
            )
        if not isinstance(citations, list) or len(citations) == 0 or not all(
            isinstance(c, str) and c.strip() for c in citations
        ):
            errors.append(
                f"{ctx}: FAIL-CLOSED M2/M3 maturity gate violation: empirical_citations must be non-empty"
            )


def validate_matter64(m64: Any, ctx: str, errors: list[str]) -> None:
    if not isinstance(m64, dict):
        errors.append(f"{ctx}: missing matter64 mapping")
        return

    # Exact parity with etalon-render::spectral::matter64_emf::Matter64Record::validate()
    f32_rules: tuple[tuple[str, Any], ...] = (
        ("mass_density", lambda v: v > 0.0),
        ("youngs_modulus", lambda v: v >= 0.0),
        ("shear_modulus", lambda v: v >= 0.0),
        ("poisson_ratio", lambda v: -1.0 < v <= 0.5),
        ("moisture_turgor_ratio", lambda v: 0.0 <= v <= 1.0),
        ("thermal_capacity", lambda v: v > 0.0),
        ("thermal_conductivity", lambda v: v > 0.0),
        ("yield_strength", lambda v: v >= 0.0),
        ("dielectric_permittivity", lambda v: v >= 1.0),
        ("acoustic_velocity_shear", lambda v: v >= 0.0),
        ("acoustic_velocity_bulk", lambda v: v >= 0.0),
        ("damping_loss_factor", lambda v: v >= 0.0),
        ("porosity", lambda v: 0.0 <= v <= 1.0),
        ("temperature_k", lambda v: 1.0 <= v <= 10000.0),
        ("thermal_emissivity_lwir", lambda v: 0.0 <= v <= 1.0),
    )
    for field, predicate in f32_rules:
        if field not in m64:
            errors.append(f"{ctx}: matter64 missing required field '{field}'")
            continue
        val = m64[field]
        if not _is_finite_number(val) or not predicate(float(val)):
            errors.append(f"{ctx}: matter64.{field}={val!r} out of physical bounds")

    if "biochemical_marker_id" not in m64:
        errors.append(f"{ctx}: matter64 missing required field 'biochemical_marker_id'")
    elif not _is_u32(m64["biochemical_marker_id"]):
        errors.append(
            f"{ctx}: matter64.biochemical_marker_id={m64['biochemical_marker_id']!r} must be u32"
        )


def validate_spectral_and_emf(mat: dict[str, Any], ctx: str, errors: list[str]) -> None:
    opt = mat.get("spectral_optical_bands")
    if not isinstance(opt, dict):
        errors.append(f"{ctx}: missing spectral_optical_bands")
        return
    if opt.get("waveband_profile") != "BROADBAND_SOLAR_THERMAL" or opt.get("waveband_profile_id") != 0:
        errors.append(f"{ctx}: spectral_optical_bands must bind BROADBAND_SOLAR_THERMAL (profile_id=0)")

    rho = opt.get("rho_band")
    tau = opt.get("tau_band")
    alpha = opt.get("alpha_band")
    for name, arr in (("rho_band", rho), ("tau_band", tau), ("alpha_band", alpha)):
        if not isinstance(arr, list) or len(arr) != 8:
            errors.append(f"{ctx}: spectral_optical_bands.{name} must be length-8 array")
            return
        for idx, v in enumerate(arr):
            if not _is_finite_number(v) or not (0.0 <= float(v) <= 1.0):
                errors.append(f"{ctx}: spectral_optical_bands.{name}[{idx}]={v!r} out of [0, 1]")
                return

    for b in range(8):
        s = float(rho[b]) + float(tau[b]) + float(alpha[b])
        if abs(s - 1.0) >= SPECTRAL_CONSERVATION_TOL:
            errors.append(
                f"{ctx}: band {b} conservation violation |rho+tau+alpha-1.0|={abs(s - 1.0):.2e} >= {SPECTRAL_CONSERVATION_TOL:.1e}"
            )

    m64 = mat.get("matter64", {})
    if isinstance(m64, dict) and _is_finite_number(m64.get("thermal_emissivity_lwir")):
        eps_lwir = float(m64["thermal_emissivity_lwir"])
        a7 = float(alpha[7])
        if abs(eps_lwir - a7) > KIRCHHOFF_PARITY_TOL:
            errors.append(
                f"{ctx}: Kirchhoff parity violation |eps_lwir({eps_lwir}) - alpha_7({a7})|={abs(eps_lwir - a7):.2e} > {KIRCHHOFF_PARITY_TOL:.1e}"
            )

    n_real = opt.get("refractive_index_real")
    if not _is_finite_number(n_real) or float(n_real) < 1.0:
        errors.append(f"{ctx}: refractive_index_real={n_real!r} must be >= 1.0")
    k_ext = opt.get("extinction_coeff")
    if not _is_finite_number(k_ext) or float(k_ext) < 0.0:
        errors.append(f"{ctx}: extinction_coeff={k_ext!r} must be >= 0.0")

    expected_solar_alpha = sum(float(alpha[b]) * AM15_SOLAR_1000_W_M2[b] for b in range(6)) / 1000.0
    solar_alpha = opt.get("solar_band_absorptance")
    if not _is_finite_number(solar_alpha) or abs(float(solar_alpha) - expected_solar_alpha) > 1.0e-4:
        errors.append(
            f"{ctx}: solar_band_absorptance={solar_alpha!r} disagrees with AM1.5 weighted alpha ({expected_solar_alpha:.6f})"
        )

    vis_rgb = opt.get("visible_linear_rgb_emergent")
    expected_rgb = [float(rho[3]), float(rho[2]), float(rho[1])]
    if not isinstance(vis_rgb, list) or len(vis_rgb) != 3 or any(
        not _is_finite_number(vis_rgb[i]) or abs(float(vis_rgb[i]) - expected_rgb[i]) > 1.0e-5
        for i in range(3)
    ):
        errors.append(f"{ctx}: visible_linear_rgb_emergent must equal [rho[3], rho[2], rho[1]]")

    emf = mat.get("initial_emf_wave_state")
    if isinstance(emf, dict):
        if _is_finite_number(emf.get("thermal_lwir_emissivity")):
            if abs(float(emf["thermal_lwir_emissivity"]) - float(alpha[7])) > KIRCHHOFF_PARITY_TOL:
                errors.append(f"{ctx}: initial_emf_wave_state.thermal_lwir_emissivity Kirchhoff mismatch")
        stokes = emf.get("polarization_stokes")
        if isinstance(stokes, list) and len(stokes) == 4 and all(_is_finite_number(x) for x in stokes):
            s0, s1, s2, s3 = [float(x) for x in stokes]
            if s0 < 0.0 or (s1 * s1 + s2 * s2 + s3 * s3) > s0 * s0 + 1.0e-3 * max(s0, 1.0):
                errors.append(f"{ctx}: unphysical Stokes vector {stokes!r}")
        else:
            errors.append(f"{ctx}: initial_emf_wave_state.polarization_stokes invalid")
    else:
        errors.append(f"{ctx}: missing initial_emf_wave_state")


def validate_mat5_and_dag(mat: dict[str, Any], ctx: str, errors: list[str]) -> None:
    mat5 = mat.get("mat5_optical_layers")
    if not isinstance(mat5, dict):
        errors.append(f"{ctx}: missing mat5_optical_layers")
    else:
        unit_fields = (
            "base_roughness",
            "base_metallic",
            "clearcoat_weight",
            "clearcoat_roughness",
            "subsurface_weight",
            "sheen_roughness",
            "transmission_weight",
            "detail_roughness_strength",
        )
        for f in unit_fields:
            v = mat5.get(f)
            if not _is_finite_number(v) or not (0.0 <= float(v) <= 1.0):
                errors.append(f"{ctx}: mat5.{f}={v!r} out of [0, 1]")
        for f in ("ior", "clearcoat_ior"):
            v = mat5.get(f)
            if not _is_finite_number(v) or float(v) < 1.0:
                errors.append(f"{ctx}: mat5.{f}={v!r} must be >= 1.0")
        hs = mat5.get("height_scale")
        if not _is_finite_number(hs) or not (0.0 <= float(hs) <= 0.15):
            errors.append(f"{ctx}: mat5.height_scale={hs!r} out of [0, 0.15]")
        ssa = mat5.get("subsurface_anisotropy")
        if not _is_finite_number(ssa) or not (-0.9 <= float(ssa) <= 0.9):
            errors.append(f"{ctx}: mat5.subsurface_anisotropy={ssa!r} out of [-0.9, 0.9]")
        anis = mat5.get("anisotropy_strength")
        if not _is_finite_number(anis) or not (-1.0 <= float(anis) <= 1.0):
            errors.append(f"{ctx}: mat5.anisotropy_strength={anis!r} out of [-1, 1]")
        dns = mat5.get("detail_normal_strength")
        if not _is_finite_number(dns) or not (0.0 <= float(dns) <= 4.0):
            errors.append(f"{ctx}: mat5.detail_normal_strength={dns!r} out of [0, 4]")
        tf = mat5.get("thin_film_nm")
        if not _is_finite_number(tf) or float(tf) < 0.0:
            errors.append(f"{ctx}: mat5.thin_film_nm={tf!r} must be >= 0")

    dag = mat.get("procedural_dag_recipe")
    if not isinstance(dag, dict):
        errors.append(f"{ctx}: missing procedural_dag_recipe")
        return
    if dag.get("schema") != "qualia.material_dag/v1":
        errors.append(f"{ctx}: procedural_dag_recipe.schema must be 'qualia.material_dag/v1'")
    nodes = dag.get("nodes")
    if not isinstance(nodes, list) or not (1 <= len(nodes) <= 256):
        errors.append(f"{ctx}: procedural_dag_recipe.nodes must have 1..256 entries")
        return
    node_map: dict[str, list[str]] = {}
    for n in nodes:
        if not isinstance(n, dict):
            errors.append(f"{ctx}: DAG node must be mapping")
            return
        nid = n.get("id")
        op = n.get("op")
        inputs = n.get("inputs", [])
        if not isinstance(nid, str) or not nid.strip() or nid in node_map:
            errors.append(f"{ctx}: duplicate or invalid DAG node id '{nid}'")
            return
        if op not in SUPPORTED_DAG_OPS:
            errors.append(f"{ctx}: unsupported DAG op '{op}' on node '{nid}'")
            return
        if not isinstance(inputs, list) or len(inputs) > 16:
            errors.append(f"{ctx}: invalid inputs on DAG node '{nid}'")
            return
        node_map[nid] = inputs
    for nid, inputs in node_map.items():
        for dep in inputs:
            if dep not in node_map:
                errors.append(f"{ctx}: DAG node '{nid}' references unknown input '{dep}'")
    # Cycle detection via 3-color DFS
    state: dict[str, int] = {}

    def dfs(u: str) -> bool:
        state[u] = 1
        for dep in node_map.get(u, []):
            st = state.get(dep, 0)
            if st == 1:
                return True
            if st == 0 and dfs(dep):
                return True
        state[u] = 2
        return False

    for nid in node_map:
        if state.get(nid, 0) == 0 and dfs(nid):
            errors.append(f"{ctx}: cycle detected in procedural_dag_recipe at '{nid}'")
            break

    bindings = dag.get("channel_bindings")
    if not isinstance(bindings, dict) or not bindings:
        errors.append(f"{ctx}: missing procedural_dag_recipe.channel_bindings")
    else:
        for ch, target in bindings.items():
            if target not in node_map:
                errors.append(f"{ctx}: DAG channel_binding '{ch}' references unknown node '{target}'")


def validate_catalog(master_doc: dict[str, Any], errors: list[str]) -> dict[str, dict[str, Any]]:
    validate_odrl(master_doc.get("licensing_odrl"), "master_catalog", errors)
    materials = master_doc.get("materials")
    if not isinstance(materials, list):
        errors.append("master_catalog: 'materials' must be a list")
        return {}
    if len(materials) < MIN_HERO_MATERIALS:
        errors.append(
            f"master_catalog: material count {len(materials)} < required minimum {MIN_HERO_MATERIALS}"
        )

    by_id: dict[str, dict[str, Any]] = {}
    seen_numeric: set[int] = set()
    seen_dids: set[str] = set()

    for idx, mat in enumerate(materials):
        if not isinstance(mat, dict):
            errors.append(f"material[{idx}]: entry must be a mapping")
            continue
        mid = mat.get("material_id")
        ctx = f"material[{mid or idx}]"
        if not isinstance(mid, str) or not mid.strip():
            errors.append(f"{ctx}: missing material_id")
            continue
        if mid in by_id:
            errors.append(f"{ctx}: duplicate material_id")
            continue
        by_id[mid] = mat

        nid = mat.get("numeric_matter_id")
        if not _is_u32(nid) or nid == 0 or nid in seen_numeric:
            errors.append(f"{ctx}: numeric_matter_id={nid!r} must be unique positive u32")
        else:
            seen_numeric.add(nid)

        did = mat.get("@id")
        if not isinstance(did, str) or not did.startswith("did:q42:") or did in seen_dids:
            errors.append(f"{ctx}: @id={did!r} must be unique did:q42 URI")
        else:
            seen_dids.add(did)

        fam = mat.get("family")
        domain = mat.get("entity_domain")
        if fam in NATURAL_ONLY_FAMILIES and domain != "CharacterizedForm":
            errors.append(
                f"{ctx}: natural/biosphere family '{fam}' must have entity_domain='CharacterizedForm', got '{domain}'"
            )
        elif domain not in ("CharacterizedForm", "EngineeredTwin"):
            errors.append(f"{ctx}: invalid entity_domain '{domain}'")

        validate_matter64(mat.get("matter64"), ctx, errors)
        validate_spectral_and_emf(mat, ctx, errors)
        validate_mat5_and_dag(mat, ctx, errors)
        validate_maturity_block(mat.get("commons_maturity"), ctx, errors)
        validate_odrl(mat.get("licensing_odrl"), ctx, errors)

    missing_required = sorted(REQUIRED_MATERIAL_SLUGS - set(by_id.keys()))
    if missing_required:
        errors.append(f"master_catalog: missing required hero materials: {missing_required}")

    return by_id


def validate_family_json_parity(
    master_doc: dict[str, Any], by_id: dict[str, dict[str, Any]], errors: list[str]
) -> None:
    families = master_doc.get("families")
    if not isinstance(families, list) or len(families) < 7:
        errors.append("master_catalog: expected >= 7 material families in 'families' index")
        return
    seen_from_families: set[str] = set()
    for fam_meta in families:
        rel_path = fam_meta.get("path")
        fam_name = fam_meta.get("family")
        json_path = REPO_ROOT / rel_path if isinstance(rel_path, str) else None
        if json_path is None or not json_path.is_file():
            errors.append(f"family[{fam_name}]: missing JSON file at '{rel_path}'")
            continue
        fam_doc = json.loads(json_path.read_text(encoding="utf-8"))
        validate_odrl(fam_doc.get("licensing_odrl"), f"family_json[{fam_name}]", errors)
        fam_mats = fam_doc.get("materials", [])
        if len(fam_mats) != fam_meta.get("count"):
            errors.append(f"family_json[{fam_name}]: count mismatch")
        for m in fam_mats:
            mid = m.get("material_id")
            if mid not in by_id:
                errors.append(f"family_json[{fam_name}]: unknown material '{mid}' not in master catalog")
            elif m != by_id[mid]:
                errors.append(f"family_json[{fam_name}]: data drift vs master catalog for '{mid}'")
            seen_from_families.add(mid)
    if seen_from_families != set(by_id.keys()):
        errors.append("family_json parity: union of family JSONs does not equal master catalog materials")


def validate_vertical_slice(
    vs_doc: dict[str, Any], by_id: dict[str, dict[str, Any]], errors: list[str]
) -> None:
    ctx = "vertical_slice"
    if vs_doc.get("@type") != "qdb:CharacterizedPlace" or vs_doc.get("place_kind") != "STEP":
        errors.append(f"{ctx}: root must be qdb:CharacterizedPlace with place_kind='STEP'")
    validate_odrl(vs_doc.get("licensing_odrl"), ctx, errors)

    # Check terrain substrate material references
    for mid in vs_doc.get("geodetic_anchor", {}).get("terrain_substrate_materials", []):
        if mid not in by_id:
            errors.append(f"{ctx}: unknown terrain_substrate_material '{mid}'")

    # Check multi-cohort Eucalyptus STEM-E
    tree = vs_doc.get("eucalyptus_stem_e")
    if not isinstance(tree, dict):
        errors.append(f"{ctx}: missing eucalyptus_stem_e")
        return
    if tree.get("@type") != "qdb:CharacterizedForm" or tree.get("entity_kind") != "STEM-E":
        errors.append(f"{ctx}: eucalyptus_stem_e must be qdb:CharacterizedForm (STEM-E)")

    bio = tree.get("foliar_biochemical_profile", {})
    if bio.get("material_id") != "eucalyptus_glaucous_leaf_saponin" or bio.get("material_id") not in by_id:
        errors.append(f"{ctx}: foliar_biochemical_profile must reference eucalyptus_glaucous_leaf_saponin")

    scale_bounds = tree.get("scale_bounds_m")
    if (
        not isinstance(scale_bounds, list)
        or len(scale_bounds) != 2
        or not _is_finite_number(scale_bounds[0])
        or not _is_finite_number(scale_bounds[1])
        or not (0.0 < float(scale_bounds[0]) < float(scale_bounds[1]))
        or float(scale_bounds[0]) > 1.0e-6
        or float(scale_bounds[1]) < 100.0
    ):
        errors.append(
            f"{ctx}: eucalyptus_stem_e.scale_bounds_m={scale_bounds!r} must be [min_m, max_m] finite floats covering <= 1e-6 m through >= 100 m"
        )

    cohorts = tree.get("structural_cohorts", [])
    expected_cohort_names = [
        "trunk",
        "primary_boughs",
        "secondary_branches",
        "twigs",
        "foliar_canopy",
    ]
    actual_names = [c.get("cohort_name") for c in cohorts if isinstance(c, dict)]
    if actual_names != expected_cohort_names:
        errors.append(f"{ctx}: structural_cohorts names {actual_names} != expected {expected_cohort_names}")

    prev_d_rep = float("inf")
    prev_ei = float("inf")
    for c in cohorts:
        cname = c.get("cohort_name")
        mid = c.get("material_id")
        if mid not in by_id:
            errors.append(f"{ctx}.cohort[{cname}]: unknown material_id '{mid}'")
            continue
        mat = by_id[mid]
        if c.get("matter_id") != mat["numeric_matter_id"]:
            errors.append(
                f"{ctx}.cohort[{cname}]: matter_id={c.get('matter_id')} != catalog numeric_matter_id={mat['numeric_matter_id']}"
            )
        if not all(
            _is_finite_number(c.get(k))
            for k in ("diameter_min_m", "diameter_max_m", "representative_diameter_m", "flexural_rigidity_ei_n_m2")
        ):
            errors.append(f"{ctx}.cohort[{cname}]: non-numeric diameter or flexural_rigidity_ei_n_m2")
            continue
        d_min = float(c["diameter_min_m"])
        d_max = float(c["diameter_max_m"])
        d_rep = float(c["representative_diameter_m"])
        ei = float(c["flexural_rigidity_ei_n_m2"])
        if not (0.0 < d_min <= d_rep <= d_max):
            errors.append(f"{ctx}.cohort[{cname}]: invalid diameter range [{d_min}, {d_rep}, {d_max}]")
        if d_rep >= prev_d_rep or ei >= prev_ei:
            errors.append(f"{ctx}.cohort[{cname}]: diameters and EI must strictly decrease from trunk to leaves")
        prev_d_rep = d_rep
        prev_ei = ei

        e_mod = float(mat["matter64"]["youngs_modulus"])
        r_rep = 0.5 * d_rep
        expected_ei = e_mod * (math.pi * (r_rep ** 4) / 4.0)
        rel_err = abs(ei - expected_ei) / max(expected_ei, 1.0e-18)
        if rel_err > 1.0e-3:
            errors.append(
                f"{ctx}.cohort[{cname}]: flexural_rigidity_ei_n_m2={ei} disagrees with E*pi*r^4/4={expected_ei:.6g} (rel_err={rel_err:.2e})"
            )

    # Check multi-scale meronymy spanning 10^2 m -> 10^-3 m -> 10^-6 m
    meronymy = tree.get("meronymy_links", [])
    if not isinstance(meronymy, list) or not meronymy:
        errors.append(f"{ctx}: eucalyptus_stem_e.meronymy_links must be non-empty list")
        meronymy = []
    relations: set[str] = set()
    scales_min: list[float] = []
    scales_max: list[float] = []
    for idx, link in enumerate(meronymy):
        if not isinstance(link, dict):
            errors.append(f"{ctx}: meronymy_links[{idx}] must be mapping")
            continue
        rel = link.get("relation")
        if isinstance(rel, str):
            relations.add(rel)
        smin = link.get("scale_min_m")
        smax = link.get("scale_max_m")
        if not _is_finite_number(smin) or not _is_finite_number(smax) or not (0.0 < float(smin) < float(smax)):
            errors.append(
                f"{ctx}: eucalyptus_stem_e.meronymy_links[{idx}] invalid scale range [{smin!r}, {smax!r}]"
            )
            continue
        scales_min.append(float(smin))
        scales_max.append(float(smax))
    for req_rel in ("hasStructuralPart", "hostsMicroOrganism", "hasCellularSample"):
        if req_rel not in relations:
            errors.append(f"{ctx}: eucalyptus_stem_e.meronymy_links missing relation '{req_rel}'")
    if not scales_min or min(scales_min) > 1.0e-6 or not scales_max or max(scales_max) < 100.0:
        errors.append(f"{ctx}: meronymy scale span must cover <= 1e-6 m through >= 100 m")

    # Check CorrelatedWindField -> .qac aero-acoustic transduction
    wind = vs_doc.get("correlated_wind_field", {})
    if wind.get("@type") != "qdb:CorrelatedWindField" or wind.get("zero_cpu_readback_required") is not True:
        errors.append(f"{ctx}: correlated_wind_field invalid or missing zero_cpu_readback_required=true")
    ac = tree.get("aero_acoustic_coupling", {})
    if ac.get("predicate") != "qrel:transducesWaveBetween" or ac.get("static_loop_prohibited") is not True:
        errors.append(f"{ctx}: aero_acoustic_coupling must declare qrel:transducesWaveBetween and static_loop_prohibited=true")

    # Check Black vs. White EngineeredTwin benchmark
    bench = vs_doc.get("differential_solar_wind_thermal_benchmark")
    if not isinstance(bench, dict):
        errors.append(f"{ctx}: missing differential_solar_wind_thermal_benchmark")
        return
    if bench.get("@type") != "qdb:EngineeredTwin" or bench.get("entity_kind") != "EngineeredTwin":
        errors.append(f"{ctx}: thermal benchmark must be typed strictly as qdb:EngineeredTwin")
    env = bench.get("solar_and_sky_environment", {})
    if not _is_finite_number(env.get("incident_solar_w_m2")) or float(env["incident_solar_w_m2"]) != 1000.0:
        errors.append(f"{ctx}: thermal benchmark incident_solar_w_m2 must be 1000.0")
    conv = bench.get("forced_convective_cooling", {})
    if not all(
        _is_finite_number(conv.get(k))
        for k in ("still_air_h_conv_w_m2_k", "steady_breeze_3_2_ms_h_conv_w_m2_k", "gust_7_8_ms_h_conv_w_m2_k")
    ):
        errors.append(f"{ctx}: convective cooling h_c(u) values must be finite numbers")
    else:
        h_still = float(conv["still_air_h_conv_w_m2_k"])
        h_breeze = float(conv["steady_breeze_3_2_ms_h_conv_w_m2_k"])
        h_gust = float(conv["gust_7_8_ms_h_conv_w_m2_k"])
        if not (0.0 < h_still < h_breeze < h_gust):
            errors.append(f"{ctx}: convective cooling h_c(u) must strictly increase with wind speed")

    assemblies = {a.get("assembly_id"): a for a in bench.get("assemblies", []) if isinstance(a, dict)}
    for asm_id, expected_panel in (
        ("carbon_black_container", "carbon_black_enamel_panel"),
        ("titanium_white_container", "titanium_white_enamel_panel"),
    ):
        asm = assemblies.get(asm_id)
        if asm is None:
            errors.append(f"{ctx}: missing assembly '{asm_id}'")
            continue
        if asm.get("panel_material_id") != expected_panel or expected_panel not in by_id:
            errors.append(f"{ctx}: assembly '{asm_id}' must reference '{expected_panel}'")
        if asm.get("fluid_material_id") != "clear_freshwater_river" or "clear_freshwater_river" not in by_id:
            errors.append(f"{ctx}: assembly '{asm_id}' must reference 'clear_freshwater_river'")

    if "carbon_black_enamel_panel" in by_id and "titanium_white_enamel_panel" in by_id:
        blk_a = float(by_id["carbon_black_enamel_panel"]["spectral_optical_bands"]["solar_band_absorptance"])
        wht_a = float(by_id["titanium_white_enamel_panel"]["spectral_optical_bands"]["solar_band_absorptance"])
        blk_e = float(by_id["carbon_black_enamel_panel"]["matter64"]["thermal_emissivity_lwir"])
        wht_e = float(by_id["titanium_white_enamel_panel"]["matter64"]["thermal_emissivity_lwir"])
        if not (0.92 <= blk_a <= 0.98 and 0.90 <= blk_e <= 0.98):
            errors.append(f"{ctx}: carbon_black_enamel_panel alpha_solar={blk_a} / eps_lwir={blk_e} outside calibrated range")
        if not (0.14 <= wht_a <= 0.22 and 0.90 <= wht_e <= 0.98):
            errors.append(f"{ctx}: titanium_white_enamel_panel alpha_solar={wht_a} / eps_lwir={wht_e} outside calibrated range")

    # Frozen Bridge §6.5 qhmc:OntologicalIndex validation (strict fail-closed)
    oi = vs_doc.get("ontological_index_preview")
    oi_ctx = f"{ctx}.ontological_index_preview"
    validate_maturity_block(oi, oi_ctx, errors)
    if not isinstance(oi, dict):
        return

    frozen_s65_keys = (
        "@context",
        "schema_version",
        "chronicle_did",
        "maturity_tier",
        "attested_solely_by_probabilistic_agent",
        "uses_legacy_hex_color_fallback",
        "entities",
        "meronymy_links",
        "tier_chunk_table",
        "structural_cohorts",
        "waveband_coverage",
        "transduction_links",
    )
    for k in frozen_s65_keys:
        if k not in oi:
            errors.append(f"{oi_ctx}: missing frozen Bridge §6.5 required key '{k}'")

    oi_context = oi.get("@context")
    if not isinstance(oi_context, list) or not all(isinstance(u, str) and u.startswith("https://") for u in oi_context):
        errors.append(f"{oi_ctx}: @context must be a list of HTTPS IRIs")
    sv = oi.get("schema_version")
    if isinstance(sv, bool) or sv != 1:
        errors.append(f"{oi_ctx}: schema_version={sv!r} must equal 1")
    cdid = oi.get("chronicle_did")
    if not isinstance(cdid, str) or not cdid.startswith("did:q42:"):
        errors.append(f"{oi_ctx}: chronicle_did={cdid!r} must start with 'did:q42:'")

    entities = oi.get("entities")
    if not isinstance(entities, list) or not entities:
        errors.append(f"{oi_ctx}: entities must be a non-empty list")
    else:
        for i, ent in enumerate(entities):
            if not isinstance(ent, dict):
                errors.append(f"{oi_ctx}.entities[{i}]: must be mapping")
                continue
            if ent.get("kind") not in ("STEM-E", "STEP", "CTH", "EngineeredTwin"):
                errors.append(f"{oi_ctx}.entities[{i}]: invalid kind '{ent.get('kind')}'")
            smin, smax = ent.get("scale_min_m"), ent.get("scale_max_m")
            if not _is_finite_number(smin) or not _is_finite_number(smax) or not (0.0 < float(smin) < float(smax)):
                errors.append(
                    f"{oi_ctx}.entities[{i}]: scale_min_m/scale_max_m must be finite positive floats with min < max (got {smin!r}, {smax!r})"
                )

    oi_mero = oi.get("meronymy_links")
    if not isinstance(oi_mero, list) or not oi_mero:
        errors.append(f"{oi_ctx}: meronymy_links must be a non-empty list")
    else:
        for i, link in enumerate(oi_mero):
            if not isinstance(link, dict):
                errors.append(f"{oi_ctx}.meronymy_links[{i}]: must be mapping")
                continue
            if link.get("relation") not in ("hasStructuralPart", "hostsMicroOrganism", "hasCellularSample"):
                errors.append(f"{oi_ctx}.meronymy_links[{i}]: invalid relation '{link.get('relation')}'")
            smin, smax = link.get("scale_min_m"), link.get("scale_max_m")
            if not _is_finite_number(smin) or not _is_finite_number(smax) or not (0.0 < float(smin) < float(smax)):
                errors.append(
                    f"{oi_ctx}.meronymy_links[{i}]: scale_min_m/scale_max_m must be finite positive floats with min < max (got {smin!r}, {smax!r})"
                )

    tct = oi.get("tier_chunk_table")
    if not isinstance(tct, list) or not tct:
        errors.append(f"{oi_ctx}: tier_chunk_table must be a non-empty list")
    else:
        for i, row in enumerate(tct):
            if not isinstance(row, dict):
                errors.append(f"{oi_ctx}.tier_chunk_table[{i}]: must be mapping")
                continue
            tier = row.get("tier")
            if isinstance(tier, bool) or not isinstance(tier, int) or not (0 <= tier <= 4):
                errors.append(f"{oi_ctx}.tier_chunk_table[{i}]: tier={tier!r} must be int in 0..=4")
            for int_field in ("byte_offset", "byte_length"):
                iv = row.get(int_field)
                if isinstance(iv, bool) or not isinstance(iv, int) or iv < 0:
                    errors.append(f"{oi_ctx}.tier_chunk_table[{i}]: {int_field}={iv!r} must be non-negative int")
            sha = row.get("sha256_hex")
            if not isinstance(sha, str) or len(sha) != 64 or not all(ch in "0123456789abcdefABCDEF" for ch in sha):
                errors.append(f"{oi_ctx}.tier_chunk_table[{i}]: sha256_hex must be 64-char hex")

    oi_cohorts = oi.get("structural_cohorts")
    if not isinstance(oi_cohorts, list) or not oi_cohorts:
        errors.append(f"{oi_ctx}: structural_cohorts must be a non-empty list")
    else:
        for i, sc in enumerate(oi_cohorts):
            if not isinstance(sc, dict):
                errors.append(f"{oi_ctx}.structural_cohorts[{i}]: must be mapping")
                continue
            dmin, dmax = sc.get("diameter_min_m"), sc.get("diameter_max_m")
            if not _is_finite_number(dmin) or not _is_finite_number(dmax) or not (0.0 < float(dmin) < float(dmax)):
                errors.append(
                    f"{oi_ctx}.structural_cohorts[{i}]: diameter_min_m/diameter_max_m invalid ({dmin!r}, {dmax!r})"
                )
            if not _is_u32(sc.get("matter_id")) or sc.get("matter_id") == 0:
                errors.append(f"{oi_ctx}.structural_cohorts[{i}]: matter_id must be positive u32")

    wcov = oi.get("waveband_coverage")
    if not isinstance(wcov, list) or not wcov:
        errors.append(f"{oi_ctx}: waveband_coverage must be a non-empty list")
    else:
        for i, wb in enumerate(wcov):
            if not isinstance(wb, dict):
                errors.append(f"{oi_ctx}.waveband_coverage[{i}]: must be mapping")
                continue
            if wb.get("wave_domain") not in ("electromagnetic-emf", "mechanical-acoustic-qac"):
                errors.append(f"{oi_ctx}.waveband_coverage[{i}]: invalid wave_domain '{wb.get('wave_domain')}'")
            fmin, fmax = wb.get("min_freq_hz"), wb.get("max_freq_hz")
            if not _is_finite_number(fmin) or not _is_finite_number(fmax) or not (0.0 <= float(fmin) <= float(fmax)):
                errors.append(
                    f"{oi_ctx}.waveband_coverage[{i}]: min_freq_hz/max_freq_hz must be finite non-negative floats with 0.0 <= min <= max (got {fmin!r}, {fmax!r})"
                )

    tlinks = oi.get("transduction_links")
    if not isinstance(tlinks, list) or not tlinks:
        errors.append(f"{oi_ctx}: transduction_links must be a non-empty list")
    else:
        for i, tl in enumerate(tlinks):
            if not isinstance(tl, dict) or not all(
                isinstance(tl.get(k), str) and tl.get(k).strip()
                for k in ("emf_uri", "qac_uri", "transducer_kind")
            ):
                errors.append(f"{oi_ctx}.transduction_links[{i}]: must declare non-empty emf_uri, qac_uri, transducer_kind")


def scan_prohibited_vocabulary(text: str, source_label: str, errors: list[str]) -> None:
    for rule_name, pattern in PROHIBITED_VOCAB_PATTERNS:
        match = pattern.search(text)
        if match:
            errors.append(
                f"VOCAB-FIREWALL [{source_label}]: matched prohibited rule '{rule_name}' ('{match.group(0)}')"
            )


def validate_n3_exports(
    master_doc: dict[str, Any],
    vs_doc: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
    errors: list[str],
) -> dict[str, int]:
    """Fail-closed verification of deterministic v1.9 Notation3 (.n3) exports, syntax, and triples."""
    scripts_dir = str(Path(__file__).resolve().parent)
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import export_v19_n3  # noqa: PLC0415

    expected_map = {
        HERO_MATERIALS_N3_PATH: export_v19_n3.render_hero_materials_n3(master_doc),
        VERTICAL_SLICE_N3_PATH: export_v19_n3.render_vertical_slice_n3(vs_doc, by_id),
    }

    triple_counts: dict[str, int] = {}
    required_prefixes = (
        "https://ns.civics.au/qualiadb/core#",
        "https://ns.civics.au/qualiadb/relations#",
        "https://ns.civics.au/qualiadb/hmc-index#",
        "https://ns.civics.au/qualiadb/semantic-instruments#",
        "https://ns.civics.au/qualiadb/production#",
        "https://ns.civics.au/qualia-poiesis/biosphere-techne#",
        "https://ns.civics.au/etalon/compute#",
        "https://ns.civics.au/anvil/hardware#",
    )

    for path, expected_text in expected_map.items():
        rel = str(path.relative_to(REPO_ROOT))
        if not path.is_file():
            errors.append(f"n3_export[{rel}]: missing required v1.9 N3 export")
            continue
        actual_text = path.read_text(encoding="utf-8")
        if actual_text != expected_text:
            errors.append(
                f"n3_export[{rel}]: non-deterministic drift vs scripts/export_v19_n3.py (run python3 scripts/export_v19_n3.py)"
            )
        scan_prohibited_vocabulary(actual_text, rel, errors)
        for ns in required_prefixes:
            if ns not in actual_text:
                errors.append(f"n3_export[{rel}]: missing canonical v1.9 namespace '{ns}'")
        if "PC-PAYDOWN-1.0" not in actual_text or "odrl:hasPolicy" not in actual_text:
            errors.append(f"n3_export[{rel}]: missing PC-PAYDOWN-1.0 / odrl:hasPolicy triples")

        if rdflib is not None:
            g = rdflib.Graph()
            try:
                g.parse(data=actual_text, format="n3")
            except Exception as exc:  # pragma: no cover - fail closed on syntax error
                errors.append(f"n3_export[{rel}]: rdflib N3 parse error: {exc}")
            else:
                triple_counts[rel] = len(g)
                if len(g) == 0:
                    errors.append(f"n3_export[{rel}]: parsed 0 triples")

    # Verify all 32 material DIDs appear in hero_materials_v19.n3
    if HERO_MATERIALS_N3_PATH.is_file():
        mat_n3 = HERO_MATERIALS_N3_PATH.read_text(encoding="utf-8")
        for mid, mat in by_id.items():
            if f"<{mat['@id']}>" not in mat_n3:
                errors.append(f"n3_export[hero_materials_v19.n3]: missing material node '{mid}' (<{mat['@id']}>)")

    # Verify key vertical slice predicates appear in phase3_vertical_slice_v19.n3
    if VERTICAL_SLICE_N3_PATH.is_file():
        vs_n3 = VERTICAL_SLICE_N3_PATH.read_text(encoding="utf-8")
        for token in (
            "qdb:CharacterizedPlace",
            "qdb:CharacterizedForm",
            "qdb:EngineeredTwin",
            "qhmc:StructuralCohortSelector",
            "qrel:hasStructuralPart",
            "qrel:hostsMicroOrganism",
            "qrel:hasCellularSample",
            "qrel:transducesWaveBetween",
            "qinst:SemanticInstrument rdfs:subClassOf si:SemanticInstrument",
        ):
            if token not in vs_n3:
                errors.append(f"n3_export[phase3_vertical_slice_v19.n3]: missing required v1.9 construct '{token}'")

    return triple_counts


_SCI_FLOAT_STR_RE = re.compile(r"^[+-]?\d+(?:\.\d+)?[eE][+-]?\d+$")


def scan_stringified_scientific_floats(obj: Any, source_label: str, errors: list[str], path: str = "") -> None:
    """Fail-closed guard catching YAML 1.1 unsigned scientific-notation literals parsed as str."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            scan_stringified_scientific_floats(v, source_label, errors, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            scan_stringified_scientific_floats(v, source_label, errors, f"{path}[{i}]")
    elif isinstance(obj, str) and _SCI_FLOAT_STR_RE.match(obj.strip()):
        errors.append(
            f"YAML11-FLOAT-GUARD [{source_label}{path}]: scientific literal parsed as str ({obj!r}); use explicit +/- exponent or decimal"
        )


def validate_dag_qac_profiles(
    dq_doc: dict[str, Any], by_id: dict[str, dict[str, Any]], errors: list[str]
) -> dict[str, int]:
    """Fail-closed validation of materials/procedural_dag_and_qac_profiles.q42.yaml (Phase 1c)."""
    ctx = "dag_qac_profiles"
    if not isinstance(dq_doc, dict):
        errors.append(f"{ctx}: root must be a mapping")
        return {}
    validate_odrl(dq_doc.get("licensing_odrl"), ctx, errors)
    scan_stringified_scientific_floats(dq_doc, ctx, errors)

    arch = dq_doc.get("svt_pyramid_architecture")
    if not isinstance(arch, dict):
        errors.append(f"{ctx}: missing svt_pyramid_architecture")
    else:
        if arch.get("tile_px") != 256 or arch.get("gutter_px") != 4:
            errors.append(f"{ctx}: svt_pyramid_architecture must specify tile_px=256, gutter_px=4")
        if arch.get("master_height_normal_format") != "EXR_16BIT_HALF_LOSSLESS":
            errors.append(f"{ctx}: master_height_normal_format must be EXR_16BIT_HALF_LOSSLESS")
        if arch.get("streaming_pyramid_format") != "KTX2_UASTC":
            errors.append(f"{ctx}: streaming_pyramid_format must be KTX2_UASTC")
        if arch.get("master_sha256_immutable_across_tiers") is not True:
            errors.append(f"{ctx}: master_sha256_immutable_across_tiers must be true")

    profiles = dq_doc.get("profiles")
    if not isinstance(profiles, list):
        errors.append(f"{ctx}: 'profiles' must be a list")
        return {}

    seen_ids: set[str] = set()
    infrasound_count = 0
    ultrasound_count = 0
    wind_coupled_count = 0
    expected_tiers = (("H0", 512), ("H1", 1024), ("H3", 4096), ("H5", 16384))
    core_foliar_ids = frozenset(
        {
            "eucalyptus_glaucous_leaf_saponin",
            "casuarina_cladode_needles",
            "riparian_sedge_blade",
        }
    )

    for idx, prof in enumerate(profiles):
        if not isinstance(prof, dict):
            errors.append(f"{ctx}[{idx}]: profile entry must be a mapping")
            continue
        mid = prof.get("material_id")
        pctx = f"{ctx}[{mid or idx}]"
        if not isinstance(mid, str) or mid not in by_id:
            errors.append(f"{pctx}: unknown material_id '{mid}' not in hero_materials_m64_spectral.q42.yaml")
            continue
        if mid in seen_ids:
            errors.append(f"{pctx}: duplicate material_id")
            continue
        seen_ids.add(mid)
        mat = by_id[mid]

        if prof.get("numeric_matter_id") != mat["numeric_matter_id"]:
            errors.append(f"{pctx}: numeric_matter_id mismatch vs hero catalog")
        if prof.get("family") != mat["family"]:
            errors.append(f"{pctx}: family mismatch vs hero catalog")
        if prof.get("material_uri") != mat["@id"]:
            errors.append(f"{pctx}: material_uri mismatch vs hero catalog")

        # Validate SVT DAG tier budgets (strict monotonic H0 < H1 < H3 < H5)
        svt = prof.get("svt_dag_target")
        if not isinstance(svt, dict):
            errors.append(f"{pctx}: missing svt_dag_target")
        else:
            if svt.get("dag_schema") != "qualia.material_dag/v1":
                errors.append(f"{pctx}: dag_schema must be 'qualia.material_dag/v1'")
            if svt.get("dag_seed") != mat["procedural_dag_recipe"]["seed"]:
                errors.append(f"{pctx}: dag_seed mismatch vs hero catalog procedural_dag_recipe")
            if svt.get("tile_px") != 256 or svt.get("gutter_px") != 4:
                errors.append(f"{pctx}: svt_dag_target must specify tile_px=256, gutter_px=4")
            if svt.get("master_height_normal_format") != "EXR_16BIT_HALF_LOSSLESS":
                errors.append(f"{pctx}: svt_dag_target.master_height_normal_format must be EXR_16BIT_HALF_LOSSLESS")
            if svt.get("streaming_pyramid_format") != "KTX2_UASTC":
                errors.append(f"{pctx}: svt_dag_target.streaming_pyramid_format must be KTX2_UASTC")
            if svt.get("master_sha256_immutable") is not True:
                errors.append(f"{pctx}: svt_dag_target.master_sha256_immutable must be true")

            tb = svt.get("tier_budgets")
            if not isinstance(tb, dict):
                errors.append(f"{pctx}: missing svt_dag_target.tier_budgets")
            else:
                prev_px = 0
                prev_tiles = 0
                prev_slots = 0
                prev_vram = 0.0
                for tier_key, expected_px in expected_tiers:
                    t_entry = tb.get(tier_key)
                    if not isinstance(t_entry, dict):
                        errors.append(f"{pctx}: missing SVT tier '{tier_key}'")
                        continue
                    tpx = t_entry.get("target_px")
                    ttot = t_entry.get("tiles_total")
                    tslots = t_entry.get("resident_tile_slots")
                    tvram = t_entry.get("vram_budget_mib")
                    if isinstance(tpx, bool) or tpx != expected_px:
                        errors.append(f"{pctx}.{tier_key}: target_px={tpx!r} != expected {expected_px}")
                    if isinstance(ttot, bool) or not isinstance(ttot, int) or ttot <= prev_tiles:
                        errors.append(f"{pctx}.{tier_key}: tiles_total={ttot!r} must strictly increase across H0<H1<H3<H5")
                    if isinstance(tslots, bool) or not isinstance(tslots, int) or tslots <= prev_slots:
                        errors.append(
                            f"{pctx}.{tier_key}: resident_tile_slots={tslots!r} must strictly increase across H0<H1<H3<H5"
                        )
                    if not isinstance(tvram, float) or not math.isfinite(tvram) or tvram <= prev_vram:
                        errors.append(
                            f"{pctx}.{tier_key}: vram_budget_mib={tvram!r} must be native float strictly increasing across H0<H1<H3<H5"
                        )
                    if isinstance(tpx, int) and not isinstance(tpx, bool):
                        prev_px = tpx
                    if isinstance(ttot, int) and not isinstance(ttot, bool):
                        prev_tiles = ttot
                    if isinstance(tslots, int) and not isinstance(tslots, bool):
                        prev_slots = tslots
                    if isinstance(tvram, float) and math.isfinite(tvram):
                        prev_vram = tvram
                if prev_px != 16384:
                    errors.append(f"{pctx}: final H5 target_px must reach 16384")

        # Validate .qac aero-acoustic / modal profile
        qac = prof.get("qac_acoustic_profile")
        if not isinstance(qac, dict):
            errors.append(f"{pctx}: missing qac_acoustic_profile")
            continue
        if qac.get("wave_domain") != "mechanical-acoustic-qac":
            errors.append(f"{pctx}: qac wave_domain must be 'mechanical-acoustic-qac'")
        if qac.get("static_audio_loop_prohibited") is not True:
            errors.append(f"{pctx}: FAIL-CLOSED static_audio_loop_prohibited must be true")
        if qac.get("zero_cpu_readback_required") is not True:
            errors.append(f"{pctx}: qac zero_cpu_readback_required must be true")
        if qac.get("transduction_predicate") != "qrel:transducesWaveBetween":
            errors.append(f"{pctx}: qac transduction_predicate must be 'qrel:transducesWaveBetween'")
        if not isinstance(qac.get("source_driver_uri"), str) or not qac["source_driver_uri"].startswith("did:q42:"):
            errors.append(f"{pctx}: qac source_driver_uri must be valid did:q42 URI")
        if not isinstance(qac.get("target_qac_stream_uri"), str) or not qac["target_qac_stream_uri"].startswith("did:q42:"):
            errors.append(f"{pctx}: qac target_qac_stream_uri must be valid did:q42 URI")

        fund = qac.get("fundamental_hz")
        if not isinstance(fund, float) or not math.isfinite(fund) or fund <= 0.0:
            errors.append(f"{pctx}: fundamental_hz={fund!r} must be native positive finite float")

        bands = qac.get("formant_bands_hz")
        qfs = qac.get("q_factors")
        if not isinstance(bands, list) or len(bands) < 3:
            errors.append(f"{pctx}: formant_bands_hz must have >= 3 modal frequencies")
        elif not isinstance(qfs, list) or len(qfs) != len(bands):
            errors.append(f"{pctx}: q_factors length must match formant_bands_hz")
        else:
            prev_f = 0.0
            for b_idx, (freq, qf) in enumerate(zip(bands, qfs)):
                if not isinstance(freq, float) or not math.isfinite(freq) or freq <= 0.0:
                    errors.append(f"{pctx}: formant_bands_hz[{b_idx}]={freq!r} must be native positive finite float")
                elif freq <= prev_f:
                    errors.append(f"{pctx}: formant_bands_hz must be strictly increasing (band {b_idx}: {freq} <= {prev_f})")
                else:
                    prev_f = freq
                    if freq < 20.0:
                        infrasound_count += 1
                    if freq > 20000.0:
                        ultrasound_count += 1
                if not isinstance(qf, float) or not math.isfinite(qf) or qf <= 0.0:
                    errors.append(f"{pctx}: q_factors[{b_idx}]={qf!r} must be native positive finite float")

        gain = qac.get("kinetic_energy_to_spl_gain")
        if not isinstance(gain, float) or not math.isfinite(gain) or gain <= 0.0:
            errors.append(f"{pctx}: kinetic_energy_to_spl_gain={gain!r} must be native positive finite float")

        eta_ref = qac.get("damping_loss_factor_ref")
        expected_eta = float(mat["matter64"]["damping_loss_factor"])
        if not isinstance(eta_ref, float) or not math.isfinite(eta_ref) or abs(eta_ref - expected_eta) > 1.0e-6:
            errors.append(
                f"{pctx}: damping_loss_factor_ref={eta_ref!r} disagrees with matter64.damping_loss_factor={expected_eta}"
            )

        wc = qac.get("wind_coupling")
        if not isinstance(wc, dict) or not isinstance(wc.get("wind_coupled"), bool):
            errors.append(f"{pctx}: missing or invalid wind_coupling block")
        else:
            st = wc.get("strouhal_number")
            onset = wc.get("flutter_onset_wind_m_s")
            if not isinstance(st, float) or not math.isfinite(st) or st < 0.0:
                errors.append(f"{pctx}: wind_coupling.strouhal_number={st!r} must be native non-negative float")
            if not isinstance(onset, float) or not math.isfinite(onset) or onset < 0.0:
                errors.append(f"{pctx}: wind_coupling.flutter_onset_wind_m_s={onset!r} must be native non-negative float")
            if wc["wind_coupled"]:
                wind_coupled_count += 1
            if mid in core_foliar_ids:
                if not wc["wind_coupled"] or not (isinstance(st, float) and st > 0.0) or not (isinstance(onset, float) and onset > 0.0):
                    errors.append(f"{pctx}: core foliar flutter material must be wind_coupled with positive Strouhal & onset wind")
                if qac.get("source_driver_uri") != "did:q42:ecopunk:field:cotter-bend-correlated-wind:v1":
                    errors.append(f"{pctx}: core foliar flutter material must bind CorrelatedWindField driver")

    missing = sorted(set(by_id.keys()) - seen_ids)
    if missing:
        errors.append(f"{ctx}: missing 1-to-1 material_id profiles for: {missing}")
    if infrasound_count == 0 or ultrasound_count == 0:
        errors.append(
            f"{ctx}: expected full-spectrum .qac coverage with both infrasound (<20 Hz) and ultrasound (>20 kHz) modes"
        )

    return {
        "profiles": len(seen_ids),
        "wind_coupled": wind_coupled_count,
        "infrasound_modes": infrasound_count,
        "ultrasound_modes": ultrasound_count,
    }


def run_negative_self_tests(
    master_doc: dict[str, Any], vs_doc: dict[str, Any], dq_doc: dict[str, Any]
) -> tuple[int, int, list[str]]:
    """Verify fail-closed rejection on malformed inputs AND positive DC 0.0 Hz allowance."""
    failures: list[str] = []
    negative_executed = 0
    positive_executed = 0

    def expect_reject(name: str, fn: Any) -> None:
        nonlocal negative_executed
        negative_executed += 1
        errs: list[str] = []
        fn(errs)
        if not errs:
            failures.append(f"SELF-TEST FAILED: '{name}' was NOT rejected fail-closed!")

    def expect_accept(name: str, fn: Any) -> None:
        nonlocal positive_executed
        positive_executed += 1
        errs: list[str] = []
        fn(errs)
        if errs:
            failures.append(f"SELF-TEST FAILED: '{name}' unexpectedly rejected: {errs}")

    # 1. < 30 materials
    doc_short = copy.deepcopy(master_doc)
    doc_short["materials"] = doc_short["materials"][:29]
    expect_reject("under_30_materials", lambda e: validate_catalog(doc_short, e))

    # 2. Invalid Matter64Record (negative density)
    doc_m64 = copy.deepcopy(master_doc)
    doc_m64["materials"][0]["matter64"]["mass_density"] = -10.0
    expect_reject("negative_mass_density", lambda e: validate_catalog(doc_m64, e))

    # 3. Invalid Matter64Record (Poisson ratio > 0.5)
    doc_nu = copy.deepcopy(master_doc)
    doc_nu["materials"][0]["matter64"]["poisson_ratio"] = 0.65
    expect_reject("invalid_poisson_ratio", lambda e: validate_catalog(doc_nu, e))

    # 4. Energy-creating optical band violation (rho + tau + alpha = 1.02)
    doc_energy = copy.deepcopy(master_doc)
    doc_energy["materials"][0]["spectral_optical_bands"]["rho_band"][2] += 0.02
    expect_reject("spectral_conservation_violation", lambda e: validate_catalog(doc_energy, e))

    # 5. Kirchhoff parity violation
    doc_kirch = copy.deepcopy(master_doc)
    doc_kirch["materials"][0]["matter64"]["thermal_emissivity_lwir"] = 0.50
    expect_reject("kirchhoff_parity_violation", lambda e: validate_catalog(doc_kirch, e))

    # 6. M2 AI self-attestation violation
    doc_m2_ai = copy.deepcopy(master_doc)
    doc_m2_ai["materials"][0]["commons_maturity"]["maturity_tier"] = "M2"
    doc_m2_ai["materials"][0]["commons_maturity"]["attested_solely_by_probabilistic_agent"] = True
    expect_reject("m2_ai_self_attestation", lambda e: validate_catalog(doc_m2_ai, e))

    # 7. M2 legacy HEX fallback violation
    doc_m2_hex = copy.deepcopy(master_doc)
    doc_m2_hex["materials"][0]["commons_maturity"]["maturity_tier"] = "M2"
    doc_m2_hex["materials"][0]["commons_maturity"]["uses_legacy_hex_color_fallback"] = True
    expect_reject("m2_legacy_hex_fallback", lambda e: validate_catalog(doc_m2_hex, e))

    # 8. Missing PC-PAYDOWN-1.0 ODRL metadata
    doc_odrl = copy.deepcopy(master_doc)
    doc_odrl["materials"][0]["licensing_odrl"]["perpetual_fees_prohibited"] = False
    expect_reject("odrl_perpetual_fees_allowed", lambda e: validate_catalog(doc_odrl, e))

    # 9. Natural biosphere family mislabeled as EngineeredTwin
    doc_domain = copy.deepcopy(master_doc)
    doc_domain["materials"][0]["entity_domain"] = "EngineeredTwin"
    expect_reject("natural_family_engineered_twin", lambda e: validate_catalog(doc_domain, e))

    # 10. Cyclic DAG recipe rejection
    doc_dag = copy.deepcopy(master_doc)
    doc_dag["materials"][0]["procedural_dag_recipe"]["nodes"][0]["inputs"] = ["height_blend"]
    expect_reject("cyclic_procedural_dag", lambda e: validate_catalog(doc_dag, e))

    # 11. Vertical slice broken EI proportional to r^4 scaling
    by_id = {m["material_id"]: m for m in master_doc["materials"]}
    vs_bad_ei = copy.deepcopy(vs_doc)
    vs_bad_ei["eucalyptus_stem_e"]["structural_cohorts"][0]["flexural_rigidity_ei_n_m2"] = 12345.0
    expect_reject("vertical_slice_broken_ei", lambda e: validate_vertical_slice(vs_bad_ei, by_id, e))

    # 12. Stringified YAML 1.1 waveband_coverage frequency literal must reject fail-closed
    vs_str_freq = copy.deepcopy(vs_doc)
    vs_str_freq["ontological_index_preview"]["waveband_coverage"][0]["min_freq_hz"] = "2.1413747e13"
    expect_reject("vertical_slice_stringified_waveband_freq", lambda e: validate_vertical_slice(vs_str_freq, by_id, e))

    # 13. Negative waveband_coverage frequency must reject fail-closed
    vs_neg_freq = copy.deepcopy(vs_doc)
    vs_neg_freq["ontological_index_preview"]["waveband_coverage"][0]["min_freq_hz"] = -1.0
    expect_reject("vertical_slice_negative_waveband_freq", lambda e: validate_vertical_slice(vs_neg_freq, by_id, e))

    # 14. Inverted waveband_coverage frequency (min > max) must reject fail-closed
    vs_inv_freq = copy.deepcopy(vs_doc)
    vs_inv_freq["ontological_index_preview"]["waveband_coverage"][1]["min_freq_hz"] = 500.0
    vs_inv_freq["ontological_index_preview"]["waveband_coverage"][1]["max_freq_hz"] = 100.0
    expect_reject("vertical_slice_inverted_waveband_freq", lambda e: validate_vertical_slice(vs_inv_freq, by_id, e))

    # 15. Stringified YAML 1.1 entities scale_max_m literal must reject fail-closed
    vs_str_scale = copy.deepcopy(vs_doc)
    vs_str_scale["ontological_index_preview"]["entities"][0]["scale_max_m"] = "1.0e2"
    expect_reject("vertical_slice_stringified_entity_scale", lambda e: validate_vertical_slice(vs_str_scale, by_id, e))

    # 16. Missing frozen Bridge §6.5 ontological_index_preview key must reject fail-closed
    vs_missing_s65 = copy.deepcopy(vs_doc)
    del vs_missing_s65["ontological_index_preview"]["transduction_links"]
    expect_reject("vertical_slice_missing_s65_key", lambda e: validate_vertical_slice(vs_missing_s65, by_id, e))

    # 17. Positive DC 0.0 Hz magnetometer waveband allowance (anvil-core / etalon-sense-core parity)
    vs_dc_mag = copy.deepcopy(vs_doc)
    vs_dc_mag["ontological_index_preview"]["waveband_coverage"].append(
        {
            "wave_domain": "electromagnetic-emf",
            "min_freq_hz": 0.0,
            "max_freq_hz": 100.0,
            "representation": "GEOMAGNETIC_DC_ELF_VECTOR",
            "provenance_uri": "did:q42:ecopunk:sensor:geomagnetic-inclination:v1",
        }
    )
    expect_accept("vertical_slice_dc_0hz_magnetometer_band", lambda e: validate_vertical_slice(vs_dc_mag, by_id, e))

    vs_dc_point = copy.deepcopy(vs_doc)
    vs_dc_point["ontological_index_preview"]["waveband_coverage"].append(
        {
            "wave_domain": "electromagnetic-emf",
            "min_freq_hz": 0.0,
            "max_freq_hz": 0.0,
            "representation": "GEOMAGNETIC_STATIC_DC_FIELD",
            "provenance_uri": "did:q42:ecopunk:sensor:geomagnetic-static:v1",
        }
    )
    expect_accept("vertical_slice_dc_0hz_point_band", lambda e: validate_vertical_slice(vs_dc_point, by_id, e))

    # 18. Phase 1c DAG + SVT + .qac negative fail-closed tests
    dq_static_loop = copy.deepcopy(dq_doc)
    dq_static_loop["profiles"][0]["qac_acoustic_profile"]["static_audio_loop_prohibited"] = False
    expect_reject("dag_qac_static_audio_loop_allowed", lambda e: validate_dag_qac_profiles(dq_static_loop, by_id, e))

    dq_non_mono = copy.deepcopy(dq_doc)
    dq_non_mono["profiles"][0]["svt_dag_target"]["tier_budgets"]["H0"]["resident_tile_slots"] = 512
    expect_reject("dag_qac_non_monotonic_svt_budget", lambda e: validate_dag_qac_profiles(dq_non_mono, by_id, e))

    dq_missing_id = copy.deepcopy(dq_doc)
    dq_missing_id["profiles"] = dq_missing_id["profiles"][:-1]
    expect_reject("dag_qac_missing_material_id", lambda e: validate_dag_qac_profiles(dq_missing_id, by_id, e))

    dq_str_freq = copy.deepcopy(dq_doc)
    dq_str_freq["profiles"][0]["qac_acoustic_profile"]["fundamental_hz"] = "1.25e1"
    expect_reject("dag_qac_stringified_qac_frequency", lambda e: validate_dag_qac_profiles(dq_str_freq, by_id, e))

    dq_zero_freq = copy.deepcopy(dq_doc)
    dq_zero_freq["profiles"][0]["qac_acoustic_profile"]["formant_bands_hz"][0] = 0.0
    expect_reject("dag_qac_non_positive_modal_freq", lambda e: validate_dag_qac_profiles(dq_zero_freq, by_id, e))

    # 19. Vocabulary firewall catches prohibited phrases including owl:sameAs and owl:Thing
    for bad_sample in (
        "self-" + "sovereign identity",
        "legacy 3D " + "Asset bundle",
        "owl:same" + "As link",
        "a owl:Th" + "ing .",
        "living digital " + "twin tree",
        "emergency kill-" + "switch",
    ):
        expect_reject(
            f"vocab_firewall:{bad_sample}",
            lambda e, s=bad_sample: scan_prohibited_vocabulary(s, "synthetic", e),
        )

    return negative_executed, positive_executed, failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail-closed validator for Ecopunk WP-SOTA-19 Phase 1, 1b & 1c.")
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Also execute built-in adversarial negative & positive DC 0.0 Hz self-tests.",
    )
    args = parser.parse_args()

    errors: list[str] = []

    for req_path in (MASTER_CATALOG_PATH, VERTICAL_SLICE_PATH, DAG_QAC_PROFILES_PATH):
        if not req_path.is_file():
            sys.stderr.write(f"FAIL-CLOSED: missing {req_path}\n")
            return 1

    master_text = MASTER_CATALOG_PATH.read_text(encoding="utf-8")
    vs_text = VERTICAL_SLICE_PATH.read_text(encoding="utf-8")
    dq_text = DAG_QAC_PROFILES_PATH.read_text(encoding="utf-8")
    master_doc = yaml.safe_load(master_text)
    vs_doc = yaml.safe_load(vs_text)
    dq_doc = yaml.safe_load(dq_text)

    scan_stringified_scientific_floats(master_doc, str(MASTER_CATALOG_PATH.relative_to(REPO_ROOT)), errors)
    scan_stringified_scientific_floats(vs_doc, str(VERTICAL_SLICE_PATH.relative_to(REPO_ROOT)), errors)

    by_id = validate_catalog(master_doc, errors)
    validate_family_json_parity(master_doc, by_id, errors)
    validate_vertical_slice(vs_doc, by_id, errors)
    n3_triples = validate_n3_exports(master_doc, vs_doc, by_id, errors)
    dq_stats = validate_dag_qac_profiles(dq_doc, by_id, errors)

    # Vocabulary firewall across all authored deliverables
    scan_prohibited_vocabulary(master_text, str(MASTER_CATALOG_PATH.relative_to(REPO_ROOT)), errors)
    scan_prohibited_vocabulary(vs_text, str(VERTICAL_SLICE_PATH.relative_to(REPO_ROOT)), errors)
    scan_prohibited_vocabulary(dq_text, str(DAG_QAC_PROFILES_PATH.relative_to(REPO_ROOT)), errors)
    if MATERIALS_README_PATH.is_file():
        scan_prohibited_vocabulary(
            MATERIALS_README_PATH.read_text(encoding="utf-8"),
            str(MATERIALS_README_PATH.relative_to(REPO_ROOT)),
            errors,
        )
    for fam_json in sorted(FAMILIES_DIR.glob("*.json")):
        scan_prohibited_vocabulary(
            fam_json.read_text(encoding="utf-8"),
            str(fam_json.relative_to(REPO_ROOT)),
            errors,
        )

    neg_count = 0
    pos_count = 0
    if args.self_test:
        neg_count, pos_count, st_failures = run_negative_self_tests(master_doc, vs_doc, dq_doc)
        errors.extend(st_failures)

    if errors:
        sys.stderr.write(f"VALIDATION FAILED ({len(errors)} error(s)):\n")
        for err in errors:
            sys.stderr.write(f"  - {err}\n")
        return 1

    # Summary telemetry
    fam_counts: dict[str, int] = {}
    tier_counts: dict[str, int] = {}
    for m in by_id.values():
        fam_counts[m["family"]] = fam_counts.get(m["family"], 0) + 1
        t = m["commons_maturity"]["maturity_tier"]
        tier_counts[t] = tier_counts.get(t, 0) + 1

    print("PASS: WP-SOTA-19 Phase 1, 1b & 1c Ecopunk Hero Material Library, Vertical Slice, v1.9 N3 & DAG/SVT/.qac validated 100%.")
    print(f"  Materials validated : {len(by_id)} (minimum required: {MIN_HERO_MATERIALS})")
    print(f"  Families ({len(fam_counts)})        : " + ", ".join(f"{k}={v}" for k, v in sorted(fam_counts.items())))
    print(f"  Maturity tiers      : " + ", ".join(f"{k}={v}" for k, v in sorted(tier_counts.items())))
    print(f"  Spectral tolerance  : |rho + tau + alpha - 1.0| < {SPECTRAL_CONSERVATION_TOL:.1e} (8 bands)")
    print(f"  Kirchhoff tolerance : |eps_lwir - alpha_7| <= {KIRCHHOFF_PARITY_TOL:.1e}")
    print(f"  Vertical slice      : {VERTICAL_SLICE_PATH.relative_to(REPO_ROOT)} (5 EI~r^4 cohorts + Black vs White benchmark + §6.5 OntologicalIndex)")
    if dq_stats:
        print(
            f"  DAG/SVT/.qac catalog: {dq_stats['profiles']}/32 profiles (H0<H1<H3<H5 monotonic, "
            f"wind_coupled={dq_stats['wind_coupled']}, infrasound_modes={dq_stats['infrasound_modes']}, "
            f"ultrasound_modes={dq_stats['ultrasound_modes']}, static_loops=0)"
        )
    if n3_triples:
        n3_summary = ", ".join(f"{k}={v} triples" for k, v in sorted(n3_triples.items()))
        print(f"  v1.9 N3 exports     : {n3_summary} (total={sum(n3_triples.values())} triples, byte-identical)")
    if args.self_test:
        print(f"  Adversarial self-test: {neg_count}/{neg_count} negative fail-closed gates REJECT + {pos_count}/{pos_count} DC 0.0 Hz positive gates PASS.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
