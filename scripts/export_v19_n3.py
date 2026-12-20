#!/usr/bin/env python3
"""Deterministic v1.9 Notation3 (.n3) Semantic Graph Generator for WP-SOTA-19 Phase 1b.

Compiles:
  - materials/hero_materials_m64_spectral.q42.yaml -> materials/hero_materials_v19.n3
  - vertical_slice/phase3_reference_vertical_slice.q42.yaml -> vertical_slice/phase3_vertical_slice_v19.n3

Uses the canonical v1.9 https://ns.civics.au/* namespaces from
V1.9-V1.3-RECONCILIATION-BRIDGE.md §1 (zero owl:sameAs, zero owl:Thing,
zero prohibited or weaponized vocabulary).

Usage:
  python3 scripts/export_v19_n3.py          # Generate / update .n3 exports
  python3 scripts/export_v19_n3.py --check  # Fail closed if on-disk .n3 differs

Copyright (c) 2026 Timothy Charles Holborn.
License: Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    sys.stderr.write(f"FAIL-CLOSED: PyYAML is required: {exc}\n")
    sys.exit(2)

REPO_ROOT = Path(__file__).resolve().parent.parent
MASTER_CATALOG_PATH = REPO_ROOT / "materials" / "hero_materials_m64_spectral.q42.yaml"
VERTICAL_SLICE_PATH = REPO_ROOT / "vertical_slice" / "phase3_reference_vertical_slice.q42.yaml"
HERO_MATERIALS_N3_PATH = REPO_ROOT / "materials" / "hero_materials_v19.n3"
VERTICAL_SLICE_N3_PATH = REPO_ROOT / "vertical_slice" / "phase3_vertical_slice_v19.n3"

PC_POLICY_IRI = "https://ns.webcivics.net/permissive-commons/policy/PC-PAYDOWN-1.0"
AUTHOR_DID = "did:q42:person:timothy-holborn"

V19_PREFIX_HEADER = """# Copyright (c) 2026 Timothy Charles Holborn.
# License: Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)
#          aligned with mediaprophet/license PC-PAYDOWN-1.0 (free for natural persons;
#          perpetual fees prohibited).
# Generated deterministically by scripts/export_v19_n3.py — DO NOT EDIT BY HAND.

@prefix qdb:     <https://ns.civics.au/qualiadb/core#> .
@prefix qfmt:    <https://ns.civics.au/qualiadb/formats#> .
@prefix webizen: <https://ns.civics.au/webizen/fiduciary#> .
@prefix qrel:    <https://ns.civics.au/qualiadb/relations#> .
@prefix qctx:    <https://ns.civics.au/qualiadb/infosphere-layers#> .
@prefix qqualia: <https://ns.civics.au/qualiadb/relational-qualia#> .
@prefix qjur:    <https://ns.civics.au/qualiadb/jurisprudence#> .
@prefix qtool:   <https://ns.civics.au/qualiadb/tool-modality#> .
@prefix poiesis: <https://ns.civics.au/qualia-poiesis/biosphere-techne#> .
@prefix qinst:   <https://ns.civics.au/qualiadb/semantic-instruments#> .
@prefix etalon:  <https://ns.civics.au/etalon/compute#> .
@prefix anvil:   <https://ns.civics.au/anvil/hardware#> .
@prefix qhmc:    <https://ns.civics.au/qualiadb/hmc-index#> .
@prefix qstream: <https://ns.civics.au/qualiadb/adaptive-streaming#> .
@prefix qprod:   <https://ns.civics.au/qualiadb/production#> .
@prefix qlex:    <https://ns.civics.au/qualiadb/lexicon#> .
@prefix vibe:    <https://ns.civics.au/vibescript/runtime#> .
@prefix si:      <https://ns.webizen.org/semantic-instrument/> .
@prefix pc:      <https://ns.webcivics.net/permissive-commons/> .
@prefix civics:  <https://ns.webcivics.net/civics#> .
@prefix odrl:    <http://www.w3.org/ns/odrl/2/> .
@prefix prov:    <http://www.w3.org/ns/prov#> .
@prefix rdfs:    <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos:    <http://www.w3.org/2004/02/skos/core#> .
@prefix xsd:     <http://www.w3.org/2001/XMLSchema#> .
"""


def _esc(text: str) -> str:
    escaped = (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


def _dbl(value: float | int) -> str:
    v = float(value)
    if v == 0.0:
        return '"0.0"^^xsd:double'
    text = f"{v:.10g}"
    if "." not in text and "e" not in text and "E" not in text:
        text += ".0"
    return f'"{text}"^^xsd:double'


def _int(value: int) -> str:
    return f"{int(value)}"


def _bool(value: bool) -> str:
    return "true" if value else "false"


def _csv_floats(values: list[float]) -> str:
    return _esc(",".join(f"{float(x):.6g}" for x in values))


def _render_policy_block() -> list[str]:
    return [
        f"<{PC_POLICY_IRI}>",
        "    a odrl:Policy, qtool:PurposeLimitationCharter ;",
        '    rdfs:label "Permissive Commons Finite-Recoupment Commercial Policy (PC-PAYDOWN-1.0)" ;',
        '    pc:licenceClass "PC-PAYDOWN-1.0" ;',
        '    pc:spdxBaseNotice "CC-BY-NC-ND-4.0" ;',
        "    pc:perpetualFeesProhibited true ;",
        "    pc:freeForNaturalPersons true ;",
        "    pc:nonCommercialCivicsFree true ;",
        "    pc:offlineZeroCostForNaturalPersons true ;",
        "    pc:finiteRecoupmentUnit civics:SemanticUnit ;",
        f"    prov:wasAttributedTo <{AUTHOR_DID}> .",
        "",
    ]


def render_hero_materials_n3(master_doc: dict[str, Any]) -> str:
    lines: list[str] = [V19_PREFIX_HEADER]
    lines.extend(_render_policy_block())

    cat_did = master_doc["@id"]
    materials: list[dict[str, Any]] = master_doc["materials"]
    wb = master_doc["waveband_profile"]

    lines.extend(
        [
            f"<{cat_did}>",
            "    a qprod:HeroMaterialLibrary ;",
            f"    rdfs:label {_esc(master_doc['title'])} ;",
            f"    qprod:workPacket {_esc(master_doc['work_packet'])} ;",
            f"    qprod:catalogId {_esc(master_doc['catalog_id'])} ;",
            f"    qprod:materialCount {_int(len(materials))} ;",
            f"    qhmc:wavebandProfileName {_esc(wb['name'])} ;",
            f"    qhmc:wavebandProfileId {_int(wb['profile_id'])} ;",
            f"    etalon:am15TotalSolarIrradianceWM2 {_dbl(wb['am15_total_solar_w_m2'])} ;",
            f"    odrl:hasPolicy <{PC_POLICY_IRI}> ;",
            f"    prov:wasAttributedTo <{AUTHOR_DID}> ;",
        ]
    )

    band_uris = [
        f"<did:q42:ecopunk:waveband:broadband-solar-thermal:band-{b['band']}>"
        for b in wb["bands_um"]
    ]
    lines.append("    qhmc:hasWavebandInterval " + ", ".join(band_uris) + " ;")
    mat_uris = [f"<{m['@id']}>" for m in materials]
    lines.append("    qprod:hasHeroMaterial")
    for idx, uri in enumerate(mat_uris):
        sep = " ." if idx == len(mat_uris) - 1 else " ,"
        lines.append(f"        {uri}{sep}")
    lines.append("")

    for b in wb["bands_um"]:
        b_uri = f"did:q42:ecopunk:waveband:broadband-solar-thermal:band-{b['band']}"
        lines.extend(
            [
                f"<{b_uri}>",
                "    a qhmc:WavebandCoverageDescriptor ;",
                f"    rdfs:label {_esc(b['name'])} ;",
                f"    qhmc:bandIndex {_int(b['band'])} ;",
                f"    qhmc:wavelengthMinUm {_dbl(b['min_um'])} ;",
                f"    qhmc:wavelengthMaxUm {_dbl(b['max_um'])} ;",
                f"    etalon:am15BandIrradianceWM2 {_dbl(b['am15_w_m2'])} .",
                "",
            ]
        )

    for mat in materials:
        did = mat["@id"]
        m64 = mat["matter64"]
        opt = mat["spectral_optical_bands"]
        mat5 = mat["mat5_optical_layers"]
        dag = mat["procedural_dag_recipe"]
        cm = mat["commons_maturity"]
        odrl = mat["licensing_odrl"]

        tier_class = f"qprod:{cm['maturity_class']}"
        domain_class = (
            "qdb:CharacterizedForm"
            if mat["entity_domain"] == "CharacterizedForm"
            else "qdb:EngineeredTwin"
        )
        tiers = sorted(dag.get("target_svt_tiers", {}).keys())
        tier_iris = ", ".join(f"anvil:{t}" for t in tiers)

        lines.extend(
            [
                f"<{did}>",
                "    a qdb:WaveMatterInteractionProfile, poiesis:CalibratedMaterial, qprod:HeroMaterial ;",
                f"    rdfs:label {_esc(mat['display_name'])} ;",
                f"    skos:prefLabel {_esc(mat['material_id'])} ;",
                f"    rdfs:comment {_esc(mat['summary'])} ;",
                f"    qprod:materialSlug {_esc(mat['material_id'])} ;",
                f"    etalon:numericMatterId {_int(mat['numeric_matter_id'])} ;",
                f"    qprod:materialFamily {_esc(mat['family'])} ;",
                f"    qprod:entityDomain {domain_class} ;",
                f"    etalon:massDensityKgM3 {_dbl(m64['mass_density'])} ;",
                f"    etalon:youngsModulusPa {_dbl(m64['youngs_modulus'])} ;",
                f"    etalon:shearModulusPa {_dbl(m64['shear_modulus'])} ;",
                f"    etalon:poissonRatio {_dbl(m64['poisson_ratio'])} ;",
                f"    etalon:moistureTurgorRatio {_dbl(m64['moisture_turgor_ratio'])} ;",
                f"    etalon:thermalCapacityJKgK {_dbl(m64['thermal_capacity'])} ;",
                f"    etalon:thermalConductivityWMK {_dbl(m64['thermal_conductivity'])} ;",
                f"    etalon:yieldStrengthPa {_dbl(m64['yield_strength'])} ;",
                f"    poiesis:biochemicalMarkerId {_int(m64['biochemical_marker_id'])} ;",
                f"    etalon:dielectricPermittivity {_dbl(m64['dielectric_permittivity'])} ;",
                f"    etalon:acousticVelocityShearMS {_dbl(m64['acoustic_velocity_shear'])} ;",
                f"    etalon:acousticVelocityBulkMS {_dbl(m64['acoustic_velocity_bulk'])} ;",
                f"    etalon:dampingLossFactor {_dbl(m64['damping_loss_factor'])} ;",
                f"    etalon:porosity {_dbl(m64['porosity'])} ;",
                f"    etalon:temperatureK {_dbl(m64['temperature_k'])} ;",
                f"    etalon:thermalEmissivityLwir {_dbl(m64['thermal_emissivity_lwir'])} ;",
                f"    etalon:solarBandAbsorptance {_dbl(opt['solar_band_absorptance'])} ;",
                f"    etalon:solarBandReflectance {_dbl(opt['solar_band_reflectance'])} ;",
                f"    etalon:thermalLwirEmissivity {_dbl(opt['thermal_lwir_emissivity'])} ;",
                f"    etalon:refractiveIndexReal {_dbl(opt['refractive_index_real'])} ;",
                f"    etalon:extinctionCoeff {_dbl(opt['extinction_coeff'])} ;",
                f"    etalon:rhoBandCsv {_csv_floats(opt['rho_band'])} ;",
                f"    etalon:tauBandCsv {_csv_floats(opt['tau_band'])} ;",
                f"    etalon:alphaBandCsv {_csv_floats(opt['alpha_band'])} ;",
                f"    etalon:visibleLinearRgbEmergentCsv {_csv_floats(opt['visible_linear_rgb_emergent'])} ;",
                f"    etalon:mat5BaseRoughness {_dbl(mat5['base_roughness'])} ;",
                f"    etalon:mat5BaseMetallic {_dbl(mat5['base_metallic'])} ;",
                f"    etalon:mat5Ior {_dbl(mat5['ior'])} ;",
                f"    etalon:mat5ClearcoatWeight {_dbl(mat5['clearcoat_weight'])} ;",
                f"    etalon:mat5SubsurfaceWeight {_dbl(mat5['subsurface_weight'])} ;",
                f"    etalon:mat5TransmissionWeight {_dbl(mat5['transmission_weight'])} ;",
                f"    etalon:mat5ThinFilmNm {_dbl(mat5['thin_film_nm'])} ;",
                f"    etalon:mat5HeightScale {_dbl(mat5['height_scale'])} ;",
                f"    qprod:dagRecipeSchema {_esc(dag['schema'])} ;",
                f"    qprod:dagRecipeSeed {_int(dag['seed'])} ;",
                f"    qprod:dagNodeCount {_int(len(dag['nodes']))} ;",
                f"    anvil:supportsHardwareTier {tier_iris} ;",
                f"    qprod:hasMaturityTier {tier_class} ;",
                f"    qprod:maturityTierCode {_esc(cm['maturity_tier'])} ;",
                f"    qprod:attestedSolelyByProbabilisticAgent {_bool(cm['attested_solely_by_probabilistic_agent'])} ;",
                f"    qprod:usesLegacyHexColorFallback {_bool(cm['uses_legacy_hex_color_fallback'])} ;",
            ]
        )

        if "biochemical_profile" in mat:
            lines.append(f"    poiesis:biochemicalProfile {_esc(mat['biochemical_profile'])} ;")

        for cite in cm.get("empirical_citations", []):
            lines.append(f"    prov:hadPrimarySource {_esc(cite)} ;")

        lines.extend(
            [
                f"    odrl:hasPolicy <{PC_POLICY_IRI}> ;",
                f"    pc:policyTargetIri <{odrl['odrl_policy_iri']}> ;",
                f"    prov:wasAttributedTo <{odrl['prov:wasAttributedTo']}> .",
                "",
            ]
        )

    return "\n".join(lines)


def render_vertical_slice_n3(vs_doc: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> str:
    lines: list[str] = [V19_PREFIX_HEADER]
    lines.extend(_render_policy_block())

    # Bridge §1.2 strict specialization statement (zero fork)
    lines.extend(
        [
            "qinst:SemanticInstrument rdfs:subClassOf si:SemanticInstrument .",
            "qprod:M0AgentSeededProvisionalSketch rdfs:subClassOf qprod:CommonsMaturityTier .",
            "qprod:M1StructurallyAndCohortParameterized rdfs:subClassOf qprod:CommonsMaturityTier .",
            "qprod:M2PhysicsAndPhenomenonCoupled rdfs:subClassOf qprod:CommonsMaturityTier .",
            "qprod:M3SpecialistAndCommunityAttestedBenchmark rdfs:subClassOf qprod:CommonsMaturityTier .",
            "",
        ]
    )

    place_did = vs_doc["@id"]
    geo = vs_doc["geodetic_anchor"]
    wind = vs_doc["correlated_wind_field"]
    tree = vs_doc["eucalyptus_stem_e"]
    bench = vs_doc["differential_solar_wind_thermal_benchmark"]
    oi = vs_doc["ontological_index_preview"]

    substrate_iris = ", ".join(f"<{by_id[mid]['@id']}>" for mid in geo["terrain_substrate_materials"])

    # 1. Characterized Place (STEP)
    lines.extend(
        [
            f"<{place_did}>",
            "    a qdb:CharacterizedPlace ;",
            f"    rdfs:label {_esc(vs_doc['title'])} ;",
            f"    qprod:workPacket {_esc(vs_doc['work_packet'])} ;",
            f"    qprod:placeKind {_esc(vs_doc['place_kind'])} ;",
            f"    qdb:geodeticCrs {_esc(geo['crs'])} ;",
            f"    qdb:siteName {_esc(geo['site_name'])} ;",
            f"    qdb:latitudeDeg {_dbl(geo['latitude_deg'])} ;",
            f"    qdb:longitudeDeg {_dbl(geo['longitude_deg'])} ;",
            f"    qdb:elevationAhdM {_dbl(geo['elevation_ahd_m'])} ;",
            f"    qrel:hasTerrainSubstrateMaterial {substrate_iris} ;",
            f"    qrel:containsCharacterizedForm <{tree['@id']}> ;",
            f"    qrel:containsEngineeredTwin <{bench['@id']}> ;",
            f"    qrel:governedByWindField <{wind['@id']}> ;",
            f"    qhmc:hasOntologicalIndex <{oi['chronicle_did']}> ;",
            f"    odrl:hasPolicy <{PC_POLICY_IRI}> ;",
            f"    prov:wasAttributedTo <{AUTHOR_DID}> .",
            "",
        ]
    )

    # 2. CorrelatedWindField + InstructiveDirectionEnvelope
    env_uris = [
        f"did:q42:ecopunk:wind-envelope:{e['envelope_id']}:v1"
        for e in wind["instructive_direction_envelopes"]
    ]
    ac = tree["aero_acoustic_coupling"]
    fpf = wind["fluid_pressure_field"]
    lines.extend(
        [
            f"<{wind['@id']}>",
            "    a qdb:CorrelatedWindField ;",
            f"    etalon:zeroCpuReadbackRequired {_bool(wind['zero_cpu_readback_required'])} ;",
            f"    etalon:ambientTempK {_dbl(fpf['cell_origin'][3])} ;",
            f"    etalon:relativeHumidity {_dbl(fpf['cell_dimensions'][3])} ;",
            f"    etalon:gridResolutionCsv {_esc(','.join(str(x) for x in fpf['grid_resolution']))} ;",
            "    etalon:hasDirectionEnvelope " + ", ".join(f"<{u}>" for u in env_uris) + " ;",
            f"    qrel:transducesWaveBetween <{ac['target_qac_stream_uri']}> ;",
            f"    odrl:hasPolicy <{PC_POLICY_IRI}> ;",
            f"    prov:wasAttributedTo <{AUTHOR_DID}> .",
            "",
        ]
    )

    for env, env_uri in zip(wind["instructive_direction_envelopes"], env_uris):
        lines.extend(
            [
                f"<{env_uri}>",
                "    a etalon:InstructiveDirectionEnvelope ;",
                f"    skos:prefLabel {_esc(env['envelope_id'])} ;",
                f"    etalon:envelopeMode {_esc(env['mode'])} ;",
                f"    etalon:windVectorAndGustCsv {_csv_floats(env['wind_vector_and_gust'])} ;",
                f"    etalon:timeBoundsAndPhaseCsv {_csv_floats(env['time_bounds_and_phase'])} .",
                "",
            ]
        )

    # 3. Multi-Cohort Eucalyptus viminalis STEM-E Characterized Form
    bio = tree["foliar_biochemical_profile"]
    bio_mat_did = by_id[bio["material_id"]]["@id"]
    cohort_uris = [c["q42_uri"] for c in tree["structural_cohorts"]]
    lines.extend(
        [
            f"<{tree['@id']}>",
            "    a qdb:CharacterizedForm, poiesis:BiosphereOrganism ;",
            f"    rdfs:label {_esc(tree['common_name'])} ;",
            f"    poiesis:taxonScientificName {_esc(tree['taxon_scientific_name'])} ;",
            f"    qprod:entityKind {_esc(tree['entity_kind'])} ;",
            f"    poiesis:heightM {_dbl(tree['height_m'])} ;",
            f"    poiesis:crownRadiusM {_dbl(tree['crown_radius_m'])} ;",
            f"    qhmc:scaleMinM {_dbl(tree['scale_bounds_m'][0])} ;",
            f"    qhmc:scaleMaxM {_dbl(tree['scale_bounds_m'][1])} ;",
            f"    qrel:hasFoliarBiochemicalProfile <{bio_mat_did}> ;",
            f"    poiesis:biochemicalMarkerId {_int(bio['biochemical_marker_id'])} ;",
            f"    poiesis:stomatalConductanceMolM2S {_dbl(bio['stomatal_conductance_mol_m2_s'])} ;",
            "    qhmc:hasStructuralCohort " + ", ".join(f"<{u}>" for u in cohort_uris) + " ;",
            f"    qrel:coupledToWindField <{wind['@id']}> ;",
            f"    qrel:transducesWaveBetween <{ac['target_qac_stream_uri']}> ;",
            f"    odrl:hasPolicy <{PC_POLICY_IRI}> ;",
            f"    prov:wasAttributedTo <{AUTHOR_DID}> .",
            "",
        ]
    )

    # 5 StructuralCohortSelector nodes (EI proportional to r^4)
    for c in tree["structural_cohorts"]:
        mat_did = by_id[c["material_id"]]["@id"]
        lines.extend(
            [
                f"<{c['q42_uri']}>",
                "    a qhmc:StructuralCohortSelector ;",
                f"    skos:prefLabel {_esc(c['cohort_name'])} ;",
                f"    qhmc:cohortId {_int(c['cohort_id'])} ;",
                f"    etalon:instanceOffset {_int(c['instance_offset'])} ;",
                f"    etalon:instanceCount {_int(c['instance_count'])} ;",
                f"    qhmc:diameterMinM {_dbl(c['diameter_min_m'])} ;",
                f"    qhmc:diameterMaxM {_dbl(c['diameter_max_m'])} ;",
                f"    qhmc:representativeDiameterM {_dbl(c['representative_diameter_m'])} ;",
                f"    etalon:numericMatterId {_int(c['matter_id'])} ;",
                f"    etalon:flexuralRigidityEiNM2 {_dbl(c['flexural_rigidity_ei_n_m2'])} ;",
                f"    etalon:structuralDamping {_dbl(c['structural_damping'])} ;",
                f"    etalon:cohortFlags {_int(c['flags'])} ;",
                f"    qrel:usesWaveMatterProfile <{mat_did}> ;",
                f"    qinst:drivenByInstrument <{c['semantic_instrument_uri']}> .",
                "",
            ]
        )

    # Direct directional meronymy triples + scale-bounded qhmc:MeronymyEdge nodes
    for idx, link in enumerate(tree["meronymy_links"]):
        rel = link["relation"]
        edge_uri = f"did:q42:ecopunk:meronymy:eucalyptus-viminalis-riparian-01:edge-{idx}"
        lines.extend(
            [
                f"<{link['parent_uri']}> qrel:{rel} <{link['child_uri']}> .",
                f"<{edge_uri}>",
                "    a qhmc:MeronymyEdge ;",
                f"    qhmc:parentEntity <{link['parent_uri']}> ;",
                f"    qhmc:childEntity <{link['child_uri']}> ;",
                f"    qhmc:meronymyRelation qrel:{rel} ;",
                f"    qhmc:scaleMinM {_dbl(link['scale_min_m'])} ;",
                f"    qhmc:scaleMaxM {_dbl(link['scale_max_m'])} .",
                "",
            ]
        )

    # .qac Aero-Acoustic stream descriptor
    lines.extend(
        [
            f"<{ac['target_qac_stream_uri']}>",
            "    a qhmc:WavebandCoverageDescriptor, etalon:AeroAcousticQacStream ;",
            f"    qhmc:transducerKind {_esc(ac['transducer_kind'])} ;",
            f"    etalon:staticLoopProhibited {_bool(ac['static_loop_prohibited'])} ;",
            f"    etalon:zeroCpuReadbackRequired {_bool(ac['zero_cpu_readback_required'])} ;",
            f"    qhmc:minFreqHz {_dbl(ac['waveband_min_hz'])} ;",
            f"    qhmc:maxFreqHz {_dbl(ac['waveband_max_hz'])} .",
            "",
        ]
    )

    # 4. Black vs. White Water Container / Vehicle Panel EngineeredTwin Benchmark
    senv = bench["solar_and_sky_environment"]
    conv = bench["forced_convective_cooling"]
    asm_uris = [
        f"did:q42:ecopunk:engineered-twin:assembly:{a['assembly_id']}:v1"
        for a in bench["assemblies"]
    ]
    lines.extend(
        [
            f"<{bench['@id']}>",
            "    a qdb:EngineeredTwin ;",
            f"    rdfs:label {_esc(bench['manufactured_property_class'])} ;",
            f"    qprod:entityKind {_esc(bench['entity_kind'])} ;",
            f"    etalon:zeroCpuReadbackRequired {_bool(bench['zero_cpu_readback_required'])} ;",
            f"    etalon:incidentSolarWM2 {_dbl(senv['incident_solar_w_m2'])} ;",
            f"    etalon:ambientTempK {_dbl(senv['ambient_temp_k'])} ;",
            f"    etalon:skyTempK {_dbl(senv['sky_temp_k'])} ;",
            f"    etalon:convectiveCoolingFormula {_esc(conv['formula'])} ;",
            f"    etalon:stillAirHConvWM2K {_dbl(conv['still_air_h_conv_w_m2_k'])} ;",
            f"    etalon:steadyBreezeHConvWM2K {_dbl(conv['steady_breeze_3_2_ms_h_conv_w_m2_k'])} ;",
            f"    etalon:gustHConvWM2K {_dbl(conv['gust_7_8_ms_h_conv_w_m2_k'])} ;",
            f"    qrel:coupledToWindField <{wind['@id']}> ;",
            "    qrel:hasAssembly " + ", ".join(f"<{u}>" for u in asm_uris) + " ;",
            f"    odrl:hasPolicy <{PC_POLICY_IRI}> ;",
            f"    prov:wasAttributedTo <{AUTHOR_DID}> .",
            "",
        ]
    )

    for asm, asm_uri in zip(bench["assemblies"], asm_uris):
        pg = asm["panel_geometry"]
        fg = asm["interior_fluid_geometry"]
        lines.extend(
            [
                f"<{asm_uri}>",
                "    a qdb:EngineeredTwin ;",
                f"    skos:prefLabel {_esc(asm['assembly_id'])} ;",
                f"    qrel:usesPanelMaterial <{asm['panel_material_uri']}> ;",
                f"    qrel:usesContainedFluidMaterial <{asm['fluid_material_uri']}> ;",
                f"    etalon:panelThicknessM {_dbl(pg['thickness_m'])} ;",
                f"    etalon:panelExposedAreaM2 {_dbl(pg['exposed_area_m2'])} ;",
                f"    etalon:fluidVolumeM3 {_dbl(fg['volume_m3'])} ;",
                f"    etalon:internalConductionHWM2K {_dbl(fg['h_internal_w_m2_k'])} .",
                "",
            ]
        )

    # 5. Frozen Bridge §6.5 qhmc:OntologicalIndex
    maturity_map = {
        "M0": "qprod:M0AgentSeededProvisionalSketch",
        "M1": "qprod:M1StructurallyAndCohortParameterized",
        "M2": "qprod:M2PhysicsAndPhenomenonCoupled",
        "M3": "qprod:M3SpecialistAndCommunityAttestedBenchmark",
    }
    wcov_uris = [
        f"did:q42:ecopunk:waveband-coverage:phase3-vertical-slice:{idx}"
        for idx in range(len(oi["waveband_coverage"]))
    ]
    lines.extend(
        [
            f"<{oi['chronicle_did']}>",
            "    a qhmc:OntologicalIndex, qdb:ChronicleContainer ;",
            f"    qhmc:schemaVersion {_int(oi['schema_version'])} ;",
            f"    qprod:hasMaturityTier {maturity_map[oi['maturity_tier']]} ;",
            f"    qprod:maturityTierCode {_esc(oi['maturity_tier'])} ;",
            f"    qprod:attestedSolelyByProbabilisticAgent {_bool(oi['attested_solely_by_probabilistic_agent'])} ;",
            f"    qprod:usesLegacyHexColorFallback {_bool(oi['uses_legacy_hex_color_fallback'])} ;",
            "    qhmc:hasWavebandCoverage " + ", ".join(f"<{u}>" for u in wcov_uris) + " ;",
            f"    odrl:hasPolicy <{PC_POLICY_IRI}> ;",
            f"    prov:wasAttributedTo <{AUTHOR_DID}> .",
            "",
        ]
    )

    for wb_entry, wb_uri in zip(oi["waveband_coverage"], wcov_uris):
        lines.extend(
            [
                f"<{wb_uri}>",
                "    a qhmc:WavebandCoverageDescriptor ;",
                f"    qhmc:waveDomain {_esc(wb_entry['wave_domain'])} ;",
                f"    qhmc:minFreqHz {_dbl(wb_entry['min_freq_hz'])} ;",
                f"    qhmc:maxFreqHz {_dbl(wb_entry['max_freq_hz'])} ;",
                f"    qhmc:representation {_esc(wb_entry['representation'])} ;",
                f"    prov:wasDerivedFrom <{wb_entry['provenance_uri']}> .",
                "",
            ]
        )

    for tl in oi["transduction_links"]:
        lines.append(f"<{tl['emf_uri']}> qrel:transducesWaveBetween <{tl['qac_uri']}> .")
    lines.append("")

    return "\n".join(lines)


def generate_all() -> dict[Path, str]:
    master_doc = yaml.safe_load(MASTER_CATALOG_PATH.read_text(encoding="utf-8"))
    vs_doc = yaml.safe_load(VERTICAL_SLICE_PATH.read_text(encoding="utf-8"))
    by_id = {m["material_id"]: m for m in master_doc["materials"]}
    return {
        HERO_MATERIALS_N3_PATH: render_hero_materials_n3(master_doc),
        VERTICAL_SLICE_N3_PATH: render_vertical_slice_n3(vs_doc, by_id),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic v1.9 Notation3 (.n3) exporter for Ecopunk WP-SOTA-19 Phase 1b."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify on-disk .n3 exports match deterministic generation byte-for-byte without writing.",
    )
    args = parser.parse_args()

    outputs = generate_all()
    if args.check:
        mismatches: list[str] = []
        for path, expected in outputs.items():
            if not path.is_file():
                mismatches.append(f"missing {path.relative_to(REPO_ROOT)}")
                continue
            actual = path.read_text(encoding="utf-8")
            if actual != expected:
                mismatches.append(f"drift detected in {path.relative_to(REPO_ROOT)}")
        if mismatches:
            sys.stderr.write("FAIL-CLOSED N3 DETERMINISM CHECK FAILED:\n")
            for m in mismatches:
                sys.stderr.write(f"  - {m}\n")
            return 1
        print("PASS: v1.9 N3 exports match deterministic regeneration byte-for-byte:")
        for path, expected in outputs.items():
            print(f"  - {path.relative_to(REPO_ROOT)} ({len(expected.encode('utf-8'))} bytes)")
        return 0

    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path.relative_to(REPO_ROOT)} ({len(content.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
