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

## Where verification money can change the decision

For each admitted route, the scenario lab shows **decision thresholds**: for each uncertain input, whether some
value inside its stated range flips the sign of NPV, at what value, and which confirmation would resolve it. Inputs
that cannot flip the result are listed too, because verification spent on them cannot change the decision. In
`SYNTHETIC_DEMONSTRATION` only, a fixed-seed Monte Carlo (documented triangular distributions and correlations)
adds P90/P50/P10, P(NPV < 0), EVPI and per-input EVPPI.

## Verification priority (public mode)

For each detected flare site, FAROS states what share of its observed flaring would have to be confirmed as
routine for the most favourable generic recovery archetype in its inferred context (deepwater, shallow water,
onshore; from the tracker label and ETOPO1 depth) to break even. High, medium and low priority show where a
flare-duty survey is worth paying for. Archetype costs are register assumptions and can be edited in the app. This
is never an economic result for a public site.

The 2025 headline (76 high-priority sites carrying 65 % of flare volume) is a shortlist of where to verify first,
not recoverable gas. 71 of the 76 sites qualify through the small onshore CNG archetype (G-04), whose gas value of
USD 7/MMBtu is a scenario assumption with no quoted source. The ranking holds down to USD 5/MMBtu (70 sites, 64 %
of volume). Below that the CNG package no longer breaks even and high priority falls to 5 sites (7 % of volume).
One generic package at each of the 76 sites would deliver about 12 % of the flaring observed there.

## Reporting reconciliation (NUPRC readiness)

Operators can upload reported annual flare volumes per de-identified reporting unit, linked to public flare site
IDs. FAROS compares them with the satellite estimates and classifies each unit-year as within tolerance, below,
above, not detected or not reported. It does not decide which number is right. It shows where Tier 2/3
measurement effort should go first. Regulations appear as dated context only.

## Sanitized operator review

1. Switch the sidebar to `SANITIZED_OPERATOR_REVIEW`.
2. Download the blank template (also in `docs/templates/operator_case_template.json`). Every operator input
   starts as `not_available` and every gate as `unknown`.
3. For each value you supply, set `value`, set `missing` to `null` and pick an `evidence` class (`verified`,
   `observed`, `derived`, `assumed` or `scenario`). Set each gate `state` to `pass`, `unknown` or `fail`.
4. Upload the file. It is held in the browser session only and never written to disk. FAROS refuses files with
   unknown keys, synthetic values, coordinate-like text, licence numbers or names on the deny-list.

Every export (Markdown report or full JSON run) carries the banner, mode, run_id and credit.

## Quick start (Windows)

```powershell
python -m venv $env:USERPROFILE\.venvs\faros-ng
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m pip install -r requirements.txt
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe scripts\fetch_raw.py      # World Bank workbook + checksum check
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m scripts.build_wb_snapshot
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m pytest
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m scripts.preflight --tests   # GO / NO-GO
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m streamlit run streamlit_app.py
```

No internet? Set `$env:FAROS_OFFLINE = "1"` before launching. Every page works offline, and the map draws
without background tiles. The frozen release is tag `v1.0.0`; see `docs/freeze.md` and
`docs/presentation_runsheet.md`.

Keep the venv outside OneDrive, because sync locks files during installs. The pinned versions in
`requirements.txt` load under Windows Smart App Control.

## Layout

```
streamlit_app.py            entry point (st.Page + st.navigation)
faros_ng/core/              engine, independent of Streamlit: schemas, evidence, missingness, persistence,
                            attribution, gates, flow, routes, economics, emissions, optimization, decision
faros_ng/data/adapters/     worldbank, tropomi_gee, era5_gee, nosdra (not_available), vnf_deferred (licence-gated)
faros_ng/data/snapshots/    immutable raw data (gitignored if large) + Nigeria extracts + checksum manifests
faros_ng/countries/ng/      country pack: AOI, prices (dated references vs scenarios), regulations as dated
                            context, archetypes, asset candidates (field-label centroids), sanitization deny-list
faros_ng/pages/             Streamlit pages
faros_ng/cases.py           D-01 synthetic / public view, D-02 and D-03 failure cases, O-01 onshore,
                            blank operator template
tests/                      pytest (engine) + Streamlit AppTest (blocked-economics suppression)
presentation_fallback/      offline synthetic inputs and precomputed outputs
docs/                       assumption register, data dictionary, validation and limitations, pilot roadmap,
                            data-access spike, SPE-format note (spe_note.md), operator templates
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
* **NOAA ETOPO1** 1 arc-minute global relief model (`NOAA/NGDC/ETOPO1` through Google Earth Engine), used only to
  infer asset context (onshore, shallow water, deepwater). Amante and Eakins (2009), NOAA Technical Memorandum
  NESDIS NGDC-24, <https://doi.org/10.7289/V5C8276M>.
* **NMDPRA 2026 domestic base price and wholesale gas prices** (effective 1 April 2026), used as dated price
  references. Taken from a secondary summary, <https://www.mondaq.com/nigeria/oil-gas-electricity/1769114/>, and
  to be confirmed against the NMDPRA circular.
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

© 2026 Oduduabasi Uwah. The FAROS-NG source code and documentation are licensed under the
[Apache License 2.0](LICENSE). Keep the [NOTICE](NOTICE) file with any copy you redistribute.

The licence does not cover third-party data, which stays under its provider's terms. The World Bank page for the
2026 site-level flare volumes names no licence, so check the World Bank's terms before you reuse the Nigeria
extracts in `faros_ng/data/snapshots/`, above all for commercial work.

This repository contains no real operator data, coordinates of non-public facilities, flare-header conditions or
gas compositions. Please keep it that way in issues and pull requests.
