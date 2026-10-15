# FAROS-NG

**Flare Analytics and Recovery Opportunity Screening, Nigeria**
*Evidence-aware flare screening and recovery scenario support.*

> **Preliminary decision support. Not facility attribution, regulatory accounting, detailed design or investment approval.**

Built by **Oduduabasi Uwah**.

FAROS-NG is an operator-neutral engineering decision-support application. It uses public flare intelligence and
regional methane context to find screening candidates, assess how strong the evidence is, apply safety and
flare-duty verification gates, test relevant recovery routes and present risk-adjusted screening economics. It
does not claim facility-level measurement, legal liability or investment-grade recommendations.

Governing chain:

```
public intelligence -> evidence confidence -> safety and verification gate -> flare-duty classification
  -> eligible flow -> route feasibility -> scenario economics -> recommendation OR justified refusal
```

A refusal ("economics blocked; these confirmations are required") is a valid, intended result.

## Operating modes

Every screen and export shows one of three modes, and values never cross modes silently:

| Mode | Inputs |
|---|---|
| `PUBLIC_SCREENING` | Public data only |
| `SANITIZED_OPERATOR_REVIEW` | Operator-supplied, de-identified inputs |
| `SYNTHETIC_DEMONSTRATION` | Fabricated inputs. Demo case D-01 is a synthetic deepwater FPSO and not any real facility |

## Quick start (Windows)

```powershell
python -m venv $env:USERPROFILE\.venvs\faros-ng
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m pip install -r requirements.txt
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe scripts\fetch_raw.py      # World Bank workbook + checksum check
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m scripts.build_wb_snapshot
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m pytest
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m streamlit run streamlit_app.py
```

Keep the venv outside OneDrive, because sync locks files during installs. The pinned versions in
`requirements.txt` load under Windows Smart App Control.

## Layout

```
streamlit_app.py            entry point (st.Page + st.navigation)
faros_ng/core/              engine, independent of Streamlit: schemas, evidence, missingness, persistence,
                            attribution, gates, flow, routes, economics, emissions, optimization, decision
faros_ng/data/adapters/     worldbank, (nosdra, tropomi_gee, era5_gee, vnf_deferred)
faros_ng/data/snapshots/    immutable raw data (gitignored if large) + Nigeria extracts + checksum manifests
faros_ng/countries/ng/      country pack: AOI, prices, regulations as dated context, asset candidates
faros_ng/pages/             Streamlit pages
faros_ng/cases.py           D-01 synthetic / public view, D-02 and D-03 failure cases
tests/                      pytest (engine) + Streamlit AppTest (blocked-economics suppression)
presentation_fallback/      offline synthetic inputs and precomputed outputs
docs/                       assumption register, data dictionary, validation and limitations, pilot roadmap
```

`evaluate_case(case_input, evidence_manifest)` is deterministic. `run_id` is the SHA-256 of the canonical JSON
of datasets, inputs, assumption version and engine version.

## Data sources and credit

* **World Bank Global Gas Flaring Tracker, 2026 release** (23 June 2026), *2012-2025 Flare Volume Estimates by
  Individual Flare Location*, GFMR Partnership with the Payne Institute Earth Observation Group. Methodology:
  2026 enhanced methodology (three NOAA VIIRS satellites, revised flare catalog and calibration).
  Downloaded 15 October 2026. SHA-256 `8b6052d23c09584d5964d6549026961b5ee8529b9b882edb4073fd6e9bc40354`.
  <https://www.worldbank.org/en/programs/gasflaringreduction/global-flaring-data>
* **Copernicus Sentinel-5P TROPOMI** CH4 (`COPERNICUS/S5P/OFFL/L3_CH4`) and **ECMWF ERA5** 10 m wind
  (`ECMWF/ERA5/HOURLY`) through Google Earth Engine (noncommercial project). Used as regional context only.
* **VIIRS Nightfire (VNF)**: deferred until the EOG academic licence is approved. When VNF data is used, this
  notice applies to the README, the app footer and every derived product:
  *This product was made utilizing VIIRS Nightfire (VNF) nightly data produced by the Earth Observation Group,
  Payne Institute for Public Policy, Colorado School of Mines.*
* **NOSDRA Nigerian Gas Flare Tracker**: not reachable at build time (`not_available`). It shares VIIRS lineage
  with the World Bank data, so it is never counted as an independent confirmation.

## What FAROS-NG will not do

* Attribute a methane plume or flare to a facility as fact, or let TROPOMI raise attribution confidence.
* Treat missing data as zero.
* Mix safety, NPV and emissions into one weighted score.
* Count avoided penalties, regulatory costs or carbon credits as value.
* Output "recommended investment".

## Licence and confidentiality

This is a private repository. It contains no real operator data, coordinates of non-public facilities, flare-header
conditions or gas compositions. © 2026 Oduduabasi Uwah.
