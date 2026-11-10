# Assumption register

Version `AR-2026-10-19` (frozen at tag v1.0.0). Author: Oduduabasi Uwah. Every value is tagged with an evidence class. A value marked
`assumed` here is an engineering default, not a measurement.

## Engineering and economic defaults (D-01 synthetic case)

| ID | Parameter | Value | Class | Basis / note |
|---|---|---|---|---|
| A-01 | Capture efficiency η_c | 0.90 | assumed | Typical LP flare-gas recovery capture at screening level |
| A-02 | Conditioning efficiency η_p | 0.95 | assumed | Liquids knock-out and conditioning losses |
| A-03 | Availability | 0.92 | assumed | Applied once, to annual delivered volume |
| A-04 | LHV reference | 1000 Btu/scf | assumed | Reference fuel gas for the value bridge |
| A-05 | LHV recovered | 1150 Btu/scf | synthetic | Richer LP off-gas. D-01 only |
| A-06 | Recovery power | 180 kW per MMscfd captured | assumed | LP compression screening value |
| A-07 | Power cost | 60 USD/MWh | assumed | On-facility gas-turbine generation |
| A-08 | Discount rate | 10 % real | assumed | Screening convention |
| A-09 | Project life | 10 years | assumed | Screening convention |
| A-10 | Fuel value, fuel-gas substitution | 4.0 USD/MMBtu | scenario | Released process gas valued at an export netback |
| A-11 | Fuel value, export tie-in | 3.2 USD/MMBtu | scenario | Sales-gas netback |
| A-12 | Reinjection value | 0 | scenario | Deferred-resource value not credited |
| A-13 | CO₂ factor | 56.1 t/TJ (NCV) → 0.0592 t/MMBtu | assumed | IPCC 2006 default for natural gas |
| A-14 | Flare combustion efficiency | 0.98 | assumed | CO₂-only ledger. Methane slip excluded |
| A-15 | Recovery power CO₂ | 0.55 t/MWh | assumed | Simple-cycle gas turbine |
| A-16 | Stress ranges | multipliers on each route's own base: routine flow 0.70/1.25, fuel value 0.625/1.50, capex 1.50/0.75, opex 1.50/0.80, availability 0.92/1.04, capture efficiency 0.89/1.05, discount rate 1.20/0.80 | scenario | (adverse, favourable). Fractions clipped to [0, 1]. Probability not assigned. Also the bounds for decision thresholds and Monte Carlo |

## Monte Carlo (SYNTHETIC_DEMONSTRATION only)

| ID | Item | Value | Note |
|---|---|---|---|
| M-01 | Distribution | Triangular (min, mode = base, max) from the A-16 range | Documented assumption, not measured uncertainty |
| M-02 | Correlations (Gaussian copula) | capex~opex 0.5; capture efficiency~availability 0.3; routine flow~fuel value 0 | Larger packages cost more to run; better-engineered systems capture and run better |
| M-03 | Held fixed | discount rate, project life | Policy choices, not uncertainties |
| M-04 | Samples, seed | 4,000; seed 20261104 | Reproducible run to run |
| M-05 | EVPI / EVPPI | Invest vs do-not-invest decision; EVPPI by 20 quantile bins per input | Upper bound on what resolving that uncertainty is worth |

The engine refuses to run Monte Carlo in PUBLIC_SCREENING or SANITIZED_OPERATOR_REVIEW (`ModeViolation`). Outside
synthetic mode, value of information is given as **decision thresholds** instead: for each input, whether a value
inside its stated range flips the sign of NPV, and at what value.

## Generic archetypes for public-mode verification priority (`faros_ng/countries/ng/archetypes.py`)

All `assumed`. Common values: A-01 to A-09 (capture 0.90, conditioning 0.95, availability 0.92, LHV 1150/1000
Btu/scf, 180 kW per MMscfd at 60 USD/MWh, 10 %, 10 years). Users can edit them on the National screening page;
an edited archetype becomes `scenario` and the edit is logged.

| ID | Archetype | Context | Capacity / demand (MMscfd) | Capex (MUSD) | Opex (MUSD/yr) | Value (USD/MMBtu) | Break-even routine flow |
|---|---|---|---|---|---|---|---|
| G-01 | DW-FGS: LP FGR + onboard fuel-gas substitution | deepwater | 3.0 / 2.5 | 12.0 | 0.9 | 4.0 | 2.30 MMscfd |
| G-02 | SW-TIE: LP FGR + tie-in to existing gathering | shallow water | 5.0 / 4.5 | 20.0 | 1.5 | 2.8 | not reached |
| G-03 | ON-G2P: LP FGR + gas-to-power | onshore | 3.8 / 3.0 | 14.0 | 1.1 | 2.18 (NMDPRA 2026 domestic base price, retrieved) | not reached |
| G-04 | ON-CNG-S: small skid CNG (diesel displacement) | onshore | 0.6 / 0.5 | 3.5 | 0.35 | 7.0 | 0.41 MMscfd |

**G-04 drives the national headline.** Its gas value (USD 7/MMBtu) is a scenario with no quoted source, and 71 of
the 76 high-priority sites in 2025 qualify through it. The ranking holds down to USD 5/MMBtu (70 sites, 64 % of
volume). Below that the package no longer breaks even and high priority falls to 5 sites (7 % of volume). The
headline is a verification shortlist, not recoverable gas: one generic package at each of the 76 sites would deliver about
12 % of the flaring observed there (48 of 413 MMscfd). A sourced CNG price is an open item.

Priority rules (P-01): **high** if break-even needs at most 50 % of the site's observed annual-average flaring to
be routine; **medium** for 50-100 %; **cost-sensitive** if no archetype breaks even at its assumed cost but one
would at an all-in capex at least 70 % of the assumption, and the site is persistent and large enough to fill that
package (shallow-water tie-in: break-even capex 18.1 vs 20 MUSD assumed); **low** if more than 100 % is needed, if
no archetype is close to break-even in that context, if the site cannot fill the package, or if 5-year annual
persistence is below 0.6 (intermittent); **not assessed** if the site had no detection
in the year, coverage is below 60 %, or context is unknown. The most favourable (lowest break-even) archetype in the
context is used. This is a value-of-information statement, never an economic result for the site.

| ID | Item | Value | Class |
|---|---|---|---|
| C-01 | Deepwater threshold | water depth > 200 m (ETOPO1 bedrock, 1 arc-minute) | inferred |
| C-02 | Label/depth conflicts | 33 offshore-labelled sites at or above sea level on ETOPO1: kept as shallow water, flagged | inferred |
| R-01 | Reconciliation screening tolerance | ±30 % (user-adjustable; edits become `scenario`) | assumed |

## O-01 synthetic onshore flow station

| ID | Parameter | Value | Class |
|---|---|---|---|
| O-01a | Routine flow / maintenance / pilot / emergency | 6.0 / 0.4 / 0.1 / 0.3 MMscfd | synthetic |
| O-01b | FGR capacity (shared constraint) | 3.8 MMscfd | synthetic |
| O-01c | Capture / conditioning / availability | 0.92 / 0.93 / 0.90 | assumed |
| O-01d | LHV recovered | 1250 Btu/scf | synthetic |
| O-01e | Gas-to-power: demand, capex, opex, value | 3.0 MMscfd, 4 MUSD, 0.5 MUSD/yr, 2.18 USD/MMBtu (NMDPRA 2026 domestic base price) | synthetic / retrieved |
| O-01f | CNG: demand, capex, opex, value | 1.0 MMscfd, 8 MUSD, 1.0 MUSD/yr, 7.0 USD/MMBtu (diesel displacement) | synthetic / scenario |
| O-01g | Enabler (LP FGR) capex, opex | 10 MUSD, 0.6 MUSD/yr | synthetic |
| O-01h | Route outcomes forced for demonstration | pipeline destination unknown; mini-LNG destination unavailable; LPG/NGL compression power insufficient; export tie-in not applicable onshore | synthetic |

## Data and method choices (picked as defaults so work could continue)

| ID | Choice | Reason |
|---|---|---|
| D-01 | The Python package is `faros_ng/`. `streamlit_app.py`, `tests/`, `docs/` and `presentation_fallback/` sit at the repo root | Standard Streamlit and pytest layout |
| D-02 | The raw 47 MB World Bank workbook is gitignored. The Nigeria extract, manifest and SHA-256 are committed, and `scripts/fetch_raw.py` re-downloads and verifies the workbook | Keeps the repo light while staying reproducible |
| D-03 | World Bank site IDs become `wb2026:<id>`. Operator and field labels go in a separate `attribution` table (`wb2026-source-label-v1`) | An operator name is never part of a flare-site ID |
| D-04 | Persistence uses annual World Bank estimates only. Low coverage means < 60 % valid years in the window | No nightly persistence from annual data |
| D-05 | The TROPOMI land/sea split for coverage reporting uses ETOPO1 bedrock < 0 m | Reporting only, not a legal boundary |
| D-06 | The Niger Delta AOI is lon 3.5-9.0 E, lat 3.0-6.6 N | Covers the onshore delta, shallow water and the deepwater belt |
| D-07 | A route is admitted when it is `screening_feasible` or `conditional`. Conditions are listed with its economics | Economics stay hidden for `requires_verification`, `rejected` and `not_applicable` |
| D-08 | Enabler (LP FGR) capex and opex are added to each destination route's standalone economics | The enabler is never ranked by itself |
| D-09 | Refusals are grouped into three themes: safety design, flare duty and routine flow, destination and route | Gives a short, actionable confirmation list |
| D-10 | NUPRC Tier 2 (Q3 2026) and Tier 3 (by January 2027) appear only as dated context | Never a cost or penalty in the model |
| D-11 | Dependencies are pinned to older wheels (numpy 2.2.6, pandas 2.2.3, PuLP 2.9.0) | Windows Smart App Control blocked newer unsigned binaries |
| D-12 | The LP allocates captured gas between admitted routes as if both were built, by net value per MMscfd (gross energy value minus recovery power). It ignores capex | An operating allocation, not an investment choice. Standalone route economics carry capex |
| D-13 | Operator cases are uploaded as JSON, held in the browser session only, never written to disk. Unknown keys, synthetic values, names on the deny-list, coordinate-like text and licence numbers are refused, not silently cleaned | Confidentiality. The deny-list is `faros_ng/countries/ng/sanitization_denylist.txt` |
| D-14 | Synthetic-class values are refused outside SYNTHETIC_DEMONSTRATION, and operator-verified values are refused in PUBLIC_SCREENING | Values never cross modes silently |
| D-15 | When several admitted routes differ, the overall label reports the best route. Each route keeps its own label | One weak route should not hide a positive one, or the reverse |
| D-16 | LPG/NGL recovery is treated as taking a volume share of captured gas in the LP | Screening simplification. Liquids extraction really strips a fraction of each molecule stream |
| D-17 | Reconciliation compares operator-reported annual volumes with the sum of World Bank estimates for the public site IDs the operator links to each reporting unit. A non-detection is never summed as zero | Operator links are the attribution; FAROS never auto-assigns sites to units |
| D-18 | The synthetic reconciliation demo uses synthetic units and synthetic satellite values, never real public sites | Fabricated reports must never sit next to a real operator's flares |
| D-19 | Reported-volume uploads accept only de-identified unit IDs, the five template columns, known public site IDs and non-synthetic evidence classes | Confidentiality and mode integrity |
| D-20 | Attribution alternatives (`geodesic-neighbour-k3-v2`) are the field labels of neighbouring labelled flare sites, each at the geodesic distance of its nearest labelled neighbour, with the site itself excluded. Up to 3 within 25 km are listed by distance and none is selected. 418 labelled sites, 170 labels; the placeholder "*" is treated as unlabelled | Public data only. Field centroids were tried and rejected: a label such as Oso spans 11 flares over about 80 km, so its centroid misleads |
| D-21 | Maintenance flaring is a separate scenario: only the recovery capacity and destination headroom left after routine flow, no extra capex, evidence `scenario` | Valid only if maintenance events occur while the package runs; never blended into routine economics |
| D-22 | Gas values live in `countries/ng/prices.py`: dated, sourced references (`retrieved`) are kept apart from FAROS scenario values (`scenario`). Gas-to-power uses the NMDPRA 2026 domestic base price (2.18 USD/MMBtu, effective 2026-04-01, from secondary summaries; confirm against the circular) | One source for every price, and no invented price where a regulated one exists. This moved O-01 gas-to-power from +0.2 to -6.0 MUSD |
| D-23 | NOSDRA, ERA5 and VNF have their own adapters. NOSDRA reports `not_available` (host did not resolve on 2026-10-15). VNF refuses to load until the licence flag and local files exist, and enforces the licence's weekly public-profile limit | Status visible in the lineage panel; the VNF notice switches on automatically when VNF is in use |
