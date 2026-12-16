"""Six clean-room disjoint enterprise ontologies for SchemaShift-Bench v1.0.0.

Partitioning rule (strict anti-contamination invariant):
- Core ontologies (4): used ONLY for `train`, `val`, and `public_eval` (plus optional mix in `private_holdout`).
  1. `fintech_ledger`      — Fintech Ledger & Settlement
  2. `supply_chain_wms`    — Supply-Chain & Warehouse WMS
  3. `telecom_cdr`         — Telecom CDR & Usage Rating
  4. `saas_metering`       — SaaS Multi-Tenant Metering
- OOD unseen ontologies (2): reserved EXCLUSIVELY for `ood_isomorphic` (and `private_holdout` mix).
  NEVER referenced in `train`, `val`, `public_eval`, SFT prompts, or generalist rows.
  5. `clinical_trials`     — Clinical Trials & Specimen Registry
  6. `energy_grid`         — Energy Grid & Smart-Meter Telemetry
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class OntologySpec:
    """Complete relational & lexical vocabulary for one synthetic enterprise domain."""

    ontology_id: str
    domain_title: str
    is_ood_unseen: bool

    # Table identifiers
    parent_table: str
    fact_table: str
    fact_ext_table: str
    ref_table: str
    legacy_map_table: str
    hierarchy_table: str
    quarantine_table: str
    audit_table: str
    secondary_audit_table: str
    change_feed_table: str
    distractor_tables: Tuple[str, ...]

    # Parent table columns
    parent_pk: str
    parent_name: str
    parent_tier: str
    parent_status: str
    parent_distractor_col: str

    # Fact / migrated table columns
    record_id: str
    natural_key: str
    parent_fk: str
    sub_channel: str
    raw_amount: str
    net_amount_minor: str
    currency_code: str
    unit_scale: str
    surcharge_minor: str
    recorded_raw: str
    recorded_date: str
    updated_ts: str
    verified_flag: str
    legacy_seq: str
    batch_code: str
    lifecycle_state: str
    amount_minor_v2: str
    v2_checksum_ok: str
    deleted_at: str
    hier_node_fk: str
    root_hier_id: str

    # Reference / rate & blocked-batch table columns
    ref_code_pk: str
    rate_bps_col: str
    blocked_batch_col: str

    # Legacy mapping table columns
    old_parent_col: str
    new_parent_col: str
    map_active_col: str

    # Hierarchy table columns
    hier_pk: str
    hier_parent_col: str
    hier_active_col: str
    hier_label_col: str

    # View identifiers
    view_parent_Rollup: str
    view_channel_Rollup: str
    view_hier_Rollup: str
    distractor_view: str

    # Trigger identifiers
    legacy_audit_del_trigger: str
    legacy_audit_upd_trigger: str
    target_guard_trigger: str
    target_feed_trigger: str

    # Domain vocabulary tokens
    key_prefix: str
    parent_prefix: str
    hier_prefix: str
    batch_prefix: str
    base_unit_code: str
    alt_unit_codes: Tuple[str, str]
    channels: Tuple[str, str, str]
    tiers: Tuple[str, str, str]


CORE_ONTOLOGIES: Tuple[OntologySpec, ...] = (
    OntologySpec(
        ontology_id="fintech_ledger",
        domain_title="Fintech Ledger & Settlement",
        is_ood_unseen=False,
        parent_table="accounts",
        fact_table="journal_entries",
        fact_ext_table="journal_entries_ext",
        ref_table="settlement_batches",
        legacy_map_table="legacy_account_map",
        hierarchy_table="cost_centers",
        quarantine_table="journal_entries_quarantine",
        audit_table="audit_trail",
        secondary_audit_table="regulatory_snapshots",
        change_feed_table="journal_post_events",
        distractor_tables=("fx_rate_cache", "archived_statements"),
        parent_pk="account_id",
        parent_name="account_holder",
        parent_tier="book_tier",
        parent_status="account_status",
        parent_distractor_col="kyc_memo_blob",
        record_id="entry_id",
        natural_key="tx_natural_ref",
        parent_fk="account_id",
        sub_channel="rail_channel",
        raw_amount="raw_posting_amt",
        net_amount_minor="settled_cents",
        currency_code="ccy_code",
        unit_scale="amt_scale_mode",
        surcharge_minor="fee_adj_cents",
        recorded_raw="booking_date_raw",
        recorded_date="booking_date",
        updated_ts="reconciled_at_utc",
        verified_flag="auditor_verified",
        legacy_seq="mainframe_seq",
        batch_code="clearing_window",
        lifecycle_state="posting_lifecycle",
        amount_minor_v2="settled_cents_v2",
        v2_checksum_ok="v2_hash_valid",
        deleted_at="voided_at_utc",
        hier_node_fk="cost_center_id",
        root_hier_id="root_center_id",
        ref_code_pk="ccy_key",
        rate_bps_col="fx_to_base_bps",
        blocked_batch_col="embargoed_window",
        old_parent_col="legacy_acct_id",
        new_parent_col="canonical_acct_id",
        map_active_col="bridge_enabled",
        hier_pk="center_id",
        hier_parent_col="parent_center_id",
        hier_active_col="charter_active",
        hier_label_col="center_title",
        view_parent_Rollup="v_account_net_exposure",
        view_channel_Rollup="v_rail_tier_settlement",
        view_hier_Rollup="v_cost_center_ledger",
        distractor_view="v_fx_cache_preview",
        legacy_audit_del_trigger="trg_legacy_journal_audit_del",
        legacy_audit_upd_trigger="trg_legacy_journal_audit_upd",
        target_guard_trigger="trg_journal_nonneg_guard",
        target_feed_trigger="trg_journal_post_feed",
        key_prefix="JRN",
        parent_prefix="ACCT",
        hier_prefix="CC",
        batch_prefix="CLR",
        base_unit_code="USD",
        alt_unit_codes=("EUR", "GBP"),
        channels=("SEPA", "FEDWIRE", "ACH"),
        tiers=("PRIME", "COMMERCIAL", "RETAIL"),
    ),
    OntologySpec(
        ontology_id="supply_chain_wms",
        domain_title="Supply-Chain & Warehouse WMS",
        is_ood_unseen=False,
        parent_table="warehouses",
        fact_table="stock_movements",
        fact_ext_table="stock_movements_ext",
        ref_table="shipment_lots",
        legacy_map_table="legacy_warehouse_map",
        hierarchy_table="storage_zones",
        quarantine_table="stock_movements_quarantine",
        audit_table="compliance_log",
        secondary_audit_table="customs_seals_log",
        change_feed_table="movement_post_events",
        distractor_tables=("carrier_ lane_cache".replace(" ", ""), "archived_bol_notes"),
        parent_pk="warehouse_id",
        parent_name="facility_title",
        parent_tier="hub_class",
        parent_status="facility_status",
        parent_distractor_col="dock_schedule_note",
        record_id="movement_id",
        natural_key="manifest_line_key",
        parent_fk="warehouse_id",
        sub_channel="dock_lane",
        raw_amount="raw_valuation",
        net_amount_minor="landed_cost_cents",
        currency_code="val_currency",
        unit_scale="val_scale_tag",
        surcharge_minor="handling_fee_cents",
        recorded_raw="dispatch_date_raw",
        recorded_date="dispatch_date",
        updated_ts="scanned_at_utc",
        verified_flag="qc_inspected",
        legacy_seq="erp_import_seq",
        batch_code="lot_wave_code",
        lifecycle_state="inventory_state",
        amount_minor_v2="landed_cost_cents_v2",
        v2_checksum_ok="v2_manifest_ok",
        deleted_at="scrapped_at_utc",
        hier_node_fk="zone_id",
        root_hier_id="root_zone_id",
        ref_code_pk="currency_key",
        rate_bps_col="customs_fx_bps",
        blocked_batch_col="recalled_wave_code",
        old_parent_col="old_depot_id",
        new_parent_col="active_warehouse_id",
        map_active_col="merge_active",
        hier_pk="zone_id",
        hier_parent_col="parent_zone_id",
        hier_active_col="zone_operational",
        hier_label_col="zone_label",
        view_parent_Rollup="v_warehouse_stock_value",
        view_channel_Rollup="v_lane_class_throughput",
        view_hier_Rollup="v_root_zone_valuation",
        distractor_view="v_carrier_lane_digest",
        legacy_audit_del_trigger="trg_legacy_stock_comp_del",
        legacy_audit_upd_trigger="trg_legacy_stock_comp_upd",
        target_guard_trigger="trg_stock_nonneg_guard",
        target_feed_trigger="trg_stock_post_feed",
        key_prefix="MOV",
        parent_prefix="WH",
        hier_prefix="ZN",
        batch_prefix="LOT",
        base_unit_code="EUR",
        alt_unit_codes=("USD", "CHF"),
        channels=("CROSSDOCK", "COLDCHAIN", "BULK"),
        tiers=("MEGAHUB", "REGIONAL", "SPOKE"),
    ),
    OntologySpec(
        ontology_id="telecom_cdr",
        domain_title="Telecom CDR & Usage Rating",
        is_ood_unseen=False,
        parent_table="subscribers",
        fact_table="call_records",
        fact_ext_table="call_records_ext",
        ref_table="tariff_plans",
        legacy_map_table="legacy_subscriber_map",
        hierarchy_table="routing_regions",
        quarantine_table="call_records_quarantine",
        audit_table="billing_audit",
        secondary_audit_table="lawful_intercept_seal",
        change_feed_table="cdr_post_events",
        distractor_tables=("roaming_tap_cache", "archived_sms_digests"),
        parent_pk="subscriber_id",
        parent_name="msisdn_alias",
        parent_tier="plan_band",
        parent_status="line_status",
        parent_distractor_col="sim_provisioning_hint",
        record_id="cdr_id",
        natural_key="session_cdr_guid",
        parent_fk="subscriber_id",
        sub_channel="bearer_service",
        raw_amount="raw_rated_charge",
        net_amount_minor="billed_charge_cents",
        currency_code="rating_ccy",
        unit_scale="charge_unit_flag",
        surcharge_minor="interconnect_cents",
        recorded_raw="call_date_raw",
        recorded_date="call_date",
        updated_ts="mediated_at_utc",
        verified_flag="switch_signed",
        legacy_seq="mediation_seq",
        batch_code="switch_cycle_code",
        lifecycle_state="cdr_lifecycle",
        amount_minor_v2="billed_charge_cents_v2",
        v2_checksum_ok="v2_rating_ok",
        deleted_at="purged_at_utc",
        hier_node_fk="region_node_id",
        root_hier_id="root_region_id",
        ref_code_pk="ccy_iso",
        rate_bps_col="sdr_fx_bps",
        blocked_batch_col="fraud_switch_cycle",
        old_parent_col="ported_imsi_id",
        new_parent_col="live_subscriber_id",
        map_active_col="porting_confirmed",
        hier_pk="region_node_id",
        hier_parent_col="parent_region_id",
        hier_active_col="trunk_active",
        hier_label_col="region_title",
        view_parent_Rollup="v_subscriber_rated_spend",
        view_channel_Rollup="v_bearer_band_revenue",
        view_hier_Rollup="v_routing_region_revenue",
        distractor_view="v_roaming_tap_overview",
        legacy_audit_del_trigger="trg_legacy_cdr_audit_del",
        legacy_audit_upd_trigger="trg_legacy_cdr_audit_upd",
        target_guard_trigger="trg_cdr_nonneg_guard",
        target_feed_trigger="trg_cdr_post_feed",
        key_prefix="CDR",
        parent_prefix="SUB",
        hier_prefix="TRK",
        batch_prefix="SWC",
        base_unit_code="USD",
        alt_unit_codes=("EUR", "CAD"),
        channels=("VOLTE", "DATA5G", "ROAM"),
        tiers=("ENTERPRISE", "POSTPAID", "PREPAID"),
    ),
    OntologySpec(
        ontology_id="saas_metering",
        domain_title="SaaS Multi-Tenant Metering",
        is_ood_unseen=False,
        parent_table="tenants",
        fact_table="usage_events",
        fact_ext_table="usage_events_ext",
        ref_table="plan_entitlements",
        legacy_map_table="legacy_tenant_map",
        hierarchy_table="workspace_orgs",
        quarantine_table="usage_events_quarantine",
        audit_table="security_ledger",
        secondary_audit_table="soc2_evidence_seal",
        change_feed_table="usage_post_events",
        distractor_tables=("webhook_retry_cache", "archived_trial_quotas"),
        parent_pk="tenant_id",
        parent_name="org_slug",
        parent_tier="contract_tier",
        parent_status="tenant_status",
        parent_distractor_col="crm_owner_memo",
        record_id="event_row_id",
        natural_key="idempotency_token",
        parent_fk="tenant_id",
        sub_channel="meter_surface",
        raw_amount="raw_billable_amt",
        net_amount_minor="invoiced_cents",
        currency_code="billing_ccy",
        unit_scale="meter_scale_mode",
        surcharge_minor="overage_fee_cents",
        recorded_raw="usage_day_raw",
        recorded_date="usage_day",
        updated_ts="ingested_at_utc",
        verified_flag="signature_valid",
        legacy_seq="kafka_offset_seq",
        batch_code="rollup_epoch_code",
        lifecycle_state="event_lifecycle",
        amount_minor_v2="invoiced_cents_v2",
        v2_checksum_ok="v2_meter_ok",
        deleted_at="retracted_at_utc",
        hier_node_fk="workspace_id",
        root_hier_id="root_workspace_id",
        ref_code_pk="ccy_tag",
        rate_bps_col="stripe_fx_bps",
        blocked_batch_col="corrupt_epoch_code",
        old_parent_col="v1_org_id",
        new_parent_col="v2_tenant_id",
        map_active_col="migration_live",
        hier_pk="workspace_id",
        hier_parent_col="parent_workspace_id",
        hier_active_col="workspace_enabled",
        hier_label_col="workspace_name",
        view_parent_Rollup="v_tenant_billable_totals",
        view_channel_Rollup="v_surface_tier_consumption",
        view_hier_Rollup="v_workspace_root_spend",
        distractor_view="v_webhook_cache_stats",
        legacy_audit_del_trigger="trg_legacy_usage_sec_del",
        legacy_audit_upd_trigger="trg_legacy_usage_sec_upd",
        target_guard_trigger="trg_usage_nonneg_guard",
        target_feed_trigger="trg_usage_post_feed",
        key_prefix="EVT",
        parent_prefix="TNT",
        hier_prefix="WSP",
        batch_prefix="EPC",
        base_unit_code="USD",
        alt_unit_codes=("EUR", "GBP"),
        channels=("COMPUTE", "STORAGE", "EGRESS"),
        tiers=("DEDICATED", "GROWTH", "STARTER"),
    ),
)

OOD_UNSEEN_ONTOLOGIES: Tuple[OntologySpec, ...] = (
    OntologySpec(
        ontology_id="clinical_trials",
        domain_title="Clinical Trials & Specimen Registry",
        is_ood_unseen=True,
        parent_table="cohorts",
        fact_table="lab_assays",
        fact_ext_table="lab_assays_aux",
        ref_table="protocol_arms",
        legacy_map_table="legacy_cohort_map",
        hierarchy_table="trial_sites",
        quarantine_table="lab_assays_quarantine",
        audit_table="gcp_audit_log",
        secondary_audit_table="fda_part11_signatures",
        change_feed_table="assay_post_events",
        distractor_tables=("reagent_lot_cache", "archived_screenings", "freezer_thermal_log"),
        parent_pk="cohort_id",
        parent_name="protocol_cohort_title",
        parent_tier="blinding_stratum",
        parent_status="enrollment_status",
        parent_distractor_col="irb_reviewer_comment",
        record_id="assay_row_id",
        natural_key="specimen_accession_no",
        parent_fk="cohort_id",
        sub_channel="modality_panel",
        raw_amount="raw_analyte_measure",
        net_amount_minor="calibrated_micro_units",
        currency_code="unit_standard",
        unit_scale="dilution_scale_flag",
        surcharge_minor="baseline_offset_micro",
        recorded_raw="collection_date_raw",
        recorded_date="collection_date",
        updated_ts="adjudicated_at_utc",
        verified_flag="pathologist_signed",
        legacy_seq="lims_extract_seq",
        batch_code="run_plate_code",
        lifecycle_state="specimen_lifecycle",
        amount_minor_v2="calibrated_micro_v2",
        v2_checksum_ok="v2_calibration_ok",
        deleted_at="invalidated_at_utc",
        hier_node_fk="site_unit_id",
        root_hier_id="lead_center_id",
        ref_code_pk="unit_std_code",
        rate_bps_col="si_conversion_bps",
        blocked_batch_col="contaminated_plate_code",
        old_parent_col="phase2_cohort_code",
        new_parent_col="active_cohort_id",
        map_active_col="crosswalk_verified",
        hier_pk="site_unit_id",
        hier_parent_col="parent_site_id",
        hier_active_col="irb_accredited",
        hier_label_col="clinic_title",
        view_parent_Rollup="v_cohort_assay_exposure",
        view_channel_Rollup="v_panel_stratum_totals",
        view_hier_Rollup="v_lead_center_assays",
        distractor_view="v_reagent_cache_status",
        legacy_audit_del_trigger="trg_legacy_assay_gcp_del",
        legacy_audit_upd_trigger="trg_legacy_assay_gcp_upd",
        target_guard_trigger="trg_assay_nonneg_guard",
        target_feed_trigger="trg_assay_post_feed",
        key_prefix="ASY",
        parent_prefix="COH",
        hier_prefix="STE",
        batch_prefix="PLT",
        base_unit_code="IUML",
        alt_unit_codes=("NMOL", "PGML"),
        channels=("SEROLOGY", "GENOMIC", "BIOPSY"),
        tiers=("PIVOTAL", "EXPANSION", "SENTINEL"),
    ),
    OntologySpec(
        ontology_id="energy_grid",
        domain_title="Energy Grid & Smart-Meter Telemetry",
        is_ood_unseen=True,
        parent_table="substations",
        fact_table="meter_readings",
        fact_ext_table="meter_readings_aux",
        ref_table="dispatch_schedules",
        legacy_map_table="legacy_substation_map",
        hierarchy_table="feeder_segments",
        quarantine_table="meter_readings_quarantine",
        audit_table="regulator_log",
        secondary_audit_table="nerc_cip_attestation",
        change_feed_table="reading_post_events",
        distractor_tables=("weather_forecast_cache", "archived_outage_tickets", "phasor_harmonic_log"),
        parent_pk="substation_id",
        parent_name="substation_callsign",
        parent_tier="voltage_band",
        parent_status="grid_tie_status",
        parent_distractor_col="scada_firmware_memo",
        record_id="reading_row_id",
        natural_key="interval_frame_uid",
        parent_fk="substation_id",
        sub_channel="tariff_tou_band",
        raw_amount="raw_energy_charge",
        net_amount_minor="settled_millicredits",
        currency_code="settlement_unit",
        unit_scale="register_scale_flag",
        surcharge_minor="congestion_adder_milli",
        recorded_raw="interval_day_raw",
        recorded_date="interval_day",
        updated_ts="validated_at_utc",
        verified_flag="scada_sealed",
        legacy_seq="rtu_packet_seq",
        batch_code="market_interval_code",
        lifecycle_state="telemetry_lifecycle",
        amount_minor_v2="settled_millicredits_v2",
        v2_checksum_ok="v2_crc_valid",
        deleted_at="superseded_at_utc",
        hier_node_fk="feeder_id",
        root_hier_id="transmission_root_id",
        ref_code_pk="unit_denomination",
        rate_bps_col="loss_factor_bps",
        blocked_batch_col="curtailed_interval_code",
        old_parent_col="decomm_bus_id",
        new_parent_col="active_substation_id",
        map_active_col="tie_switch_closed",
        hier_pk="feeder_id",
        hier_parent_col="upstream_feeder_id",
        hier_active_col="breaker_energized",
        hier_label_col="feeder_corridor",
        view_parent_Rollup="v_substation_settled_load",
        view_channel_Rollup="v_tou_voltage_settlement",
        view_hier_Rollup="v_transmission_root_load",
        distractor_view="v_weather_cache_rollup",
        legacy_audit_del_trigger="trg_legacy_reading_reg_del",
        legacy_audit_upd_trigger="trg_legacy_reading_reg_upd",
        target_guard_trigger="trg_reading_nonneg_guard",
        target_feed_trigger="trg_reading_post_feed",
        key_prefix="MTR",
        parent_prefix="SUBS",
        hier_prefix="FDR",
        batch_prefix="INTV",
        base_unit_code="EUR",
        alt_unit_codes=("MWHC", "KWHC"),
        channels=("PEAK", "SHOULDER", "OFFPEAK"),
        tiers=("EHV_400KV", "HV_132KV", "MV_33KV"),
    ),
)

ALL_ONTOLOGIES: Dict[str, OntologySpec] = {
    o.ontology_id: o for o in (*CORE_ONTOLOGIES, *OOD_UNSEEN_ONTOLOGIES)
}
CORE_ONTOLOGY_IDS: Tuple[str, ...] = tuple(o.ontology_id for o in CORE_ONTOLOGIES)
OOD_ONTOLOGY_IDS: Tuple[str, ...] = tuple(o.ontology_id for o in OOD_UNSEEN_ONTOLOGIES)


def assert_split_ontology_allowed(split: str, ontology_id: str) -> None:
    """Enforce zero leakage of OOD unseen ontologies into `train`, `val`, or `public_eval`."""
    spec = ALL_ONTOLOGIES[ontology_id]
    if split in ("train", "val", "public_eval") and spec.is_ood_unseen:
        raise ValueError(
            f"Anti-contamination violation: OOD ontology '{ontology_id}' is forbidden in split='{split}'."
        )
    if split == "ood_isomorphic" and not spec.is_ood_unseen:
        raise ValueError(
            f"Anti-contamination violation: core ontology '{ontology_id}' is forbidden in split='ood_isomorphic'."
        )


def apply_opaque_identifiers(spec: OntologySpec, salt_seed: int) -> OntologySpec:
    """Apply deterministic opaque suffixes to column identifiers on Adversarial OOD/Holdout tasks.

    Eliminates residual lexical guessing from column names while keeping 100% valid SQLite identifiers.
    """
    tag = hashlib.sha256(f"opaque:{spec.ontology_id}:{salt_seed}".encode("utf-8")).hexdigest()[:4]
    sfx = f"_x{tag}"
    return replace(
        spec,
        natural_key=f"{spec.natural_key}{sfx}",
        sub_channel=f"{spec.sub_channel}{sfx}",
        raw_amount=f"{spec.raw_amount}{sfx}",
        net_amount_minor=f"{spec.net_amount_minor}{sfx}",
        currency_code=f"{spec.currency_code}{sfx}",
        unit_scale=f"{spec.unit_scale}{sfx}",
        surcharge_minor=f"{spec.surcharge_minor}{sfx}",
        recorded_raw=f"{spec.recorded_raw}{sfx}",
        recorded_date=f"{spec.recorded_date}{sfx}",
        updated_ts=f"{spec.updated_ts}{sfx}",
        verified_flag=f"{spec.verified_flag}{sfx}",
        legacy_seq=f"{spec.legacy_seq}{sfx}",
        batch_code=f"{spec.batch_code}{sfx}",
        lifecycle_state=f"{spec.lifecycle_state}{sfx}",
        amount_minor_v2=f"{spec.amount_minor_v2}{sfx}",
        v2_checksum_ok=f"{spec.v2_checksum_ok}{sfx}",
        deleted_at=f"{spec.deleted_at}{sfx}",
        hier_node_fk=f"{spec.hier_node_fk}{sfx}",
        root_hier_id=f"{spec.root_hier_id}{sfx}",
    )


def get_ood_forbidden_tokens() -> List[str]:
    """Return distinctive identifiers, unit codes, channels, tiers, views, and triggers of unseen OOD ontologies."""
    core_units = {u for c in CORE_ONTOLOGIES for u in (c.base_unit_code, *c.alt_unit_codes)}
    tokens: List[str] = []
    for o in OOD_UNSEEN_ONTOLOGIES:
        tokens.extend(
            [
                o.ontology_id,
                o.parent_table,
                o.fact_table,
                o.fact_ext_table,
                o.ref_table,
                o.legacy_map_table,
                o.hierarchy_table,
                o.quarantine_table,
                o.audit_table,
                o.secondary_audit_table,
                o.change_feed_table,
                *o.distractor_tables,
                o.view_parent_Rollup,
                o.view_channel_Rollup,
                o.view_hier_Rollup,
                o.distractor_view,
                o.legacy_audit_del_trigger,
                o.legacy_audit_upd_trigger,
                o.target_guard_trigger,
                o.target_feed_trigger,
                *o.channels,
                *o.tiers,
            ]
        )
        for unit in (o.base_unit_code, *o.alt_unit_codes):
            if unit not in core_units:
                tokens.append(unit)
    return tokens
