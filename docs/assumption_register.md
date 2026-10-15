# Assumption register

Version `AR-2026-10-15`. Author: Oduduabasi Uwah. Every value is tagged with an evidence class. A value marked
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
| A-16 | Stress ranges | see `faros_ng/cases.py::STRESS` | scenario | (adverse, favourable). Probability not assigned |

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
