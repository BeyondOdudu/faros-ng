# Data dictionary

Author: Oduduabasi Uwah.

## Evidence classes (strongest to weakest)

`verified` > `observed` > `retrieved` > `derived` > `inferred` > `assumed` > `scenario` > `synthetic`.
A computed result takes its weakest input's class and is at best `derived`.

## Missingness

| Code | Meaning |
|---|---|
| `zero` | A true, evidenced zero |
| `not_detected_during_valid_observation` | Looked during valid conditions, saw nothing |
| `not_observed` | No valid observation in the window |
| `not_available` | Source exists but the value was not supplied |
| `not_applicable` | Concept does not apply |
| `not_calculated` | Blocked by an unknown or failed gate or a missing input |
| `withheld` | Deliberately not shown (confidential) |
| `unknown` | Not known |

Missing is never zero, and unknown gates return `not_calculated`.

## Canonical observation table (`ng_worldbank_2026_observations.csv`)

| Column | Type | Notes |
|---|---|---|
| obs_id | str | `source:site:year` |
| flare_site_id | str | `wb2026:m_<n>`. Never contains an operator name |
| source_id | str | `worldbank_ggft_2026` |
| dataset_version | str | Release date |
| lineage_group | str | `VIIRS` (shared with NOSDRA and VNF) |
| mode | str | Always `PUBLIC_SCREENING` |
| lat, lon | float | WGS84 |
| location | str | onshore / offshore / unknown |
| period_start, period_end, year | date/int | Annual |
| resolution | str | `annual` |
| metric | str | `flare_volume` |
| value | float | million m³ per year |
| unit | str | `million_m3_per_year` |
| missing | str/null | Missingness code |
| evidence | str | `retrieved` |
| flare_level | str | Tracker size class |

## Attribution table (`ng_worldbank_2026_attribution.csv`)

`attribution_version, flare_site_id, candidate_asset, candidate_operator, field_type, method, distance_km, rank,
evidence (inferred), note`. Indicative only.

## Asset candidates (`countries/ng/asset_candidates.csv`) and alternatives

`asset, operator, field_type, flare_site_id, lat, lon, source, evidence (inferred)`: one point per labelled World
Bank flare site. Per site, `candidates()` returns `asset, operator, distance_km, distance_order,
nearest_labelled_site, matches_source_label, attribution_version (geodesic-neighbour-k3-v2), evidence, note`, with
the site itself excluded. `distance_order` is distance only, never likelihood.

## Site context (`ng_site_context.csv`)

`flare_site_id, lat, lon, location, etopo1_elevation_m, asset_context_inferred (onshore | shallow_water |
deepwater | unknown), label_depth_conflict, context_evidence (inferred), context_source`.

## Verification priority (per site, public mode)

`archetype, break_even_mmscfd, rate_mmscfd (annual volume / 365, derived), required_routine_fraction,
priority (high | medium | cost_sensitive | low | not_assessed), capex_threshold_musd (break-even all-in capex at
full use), reason, evidence (assumed, or scenario after an edit)`. Never an
economic result.

## Reporting reconciliation

Upload columns: `unit_id, year, reported_flare_volume_mm3, evidence, linked_flare_site_ids` (semicolon-separated
`wb2026:` IDs). Output adds `satellite_mm3, satellite_status (complete | partial | not_observed |
not_detected_during_valid_observation), ratio_reported_to_satellite, status, action, independent_lineages`.
Statuses: `consistent_within_tolerance, reported_below_satellite, reported_above_satellite,
satellite_not_detected, not_reported, none_reported_none_detected`.

## Maintenance scenario (per admitted route)

`status (scenario | not_applicable | not_calculated), q_maintenance_mmscfd, q_captured_mmscfd, q_delivered_mmscfd,
controlling_constraint (maintenance_capturable | spare_recovery_capacity | spare_destination_headroom),
incremental_net_musd_per_year, incremental_npv_musd, caveat`.

## Route statuses and reason codes

Statuses: `screening_feasible`, `conditional`, `requires_verification`, `rejected`, `not_applicable`.
Reason codes: `DESTINATION_UNAVAILABLE`, `RESERVOIR_ACCEPTANCE_UNKNOWN`, `GAS_SPECIFICATION_UNKNOWN`,
`COMPRESSION_POWER_INSUFFICIENT`, `SPACE_WEIGHT_UNVERIFIED`, `SAFE_BYPASS_UNCONFIRMED`,
`ENABLER_WITHOUT_DESTINATION`, plus the supporting codes `ASSET_CONTEXT_MISMATCH`, `SAFETY_GATE_FAILED`,
`SAFETY_GATE_UNKNOWN`, `FLARE_DUTY_UNVERIFIED`, `DESTINATION_AVAILABILITY_UNKNOWN`, `RESERVOIR_ACCEPTANCE_FAILED`,
`COMPRESSION_POWER_UNKNOWN`.

## Value-of-information statuses

`could_change_decision`: a value inside the stated range makes NPV = 0, and the threshold is reported.
`no_change_within_range`: NPV keeps its sign across the whole range, so verifying this input cannot change the
screening decision. Discount rate is a policy choice and is never listed as a verification priority.

## Economic result labels

`economics_blocked`, `economic_screen_positive`, `economic_screen_negative`,
`economic_screen_positive_but_sensitive`.
