# Presentation run-sheet

Author: Oduduabasi Uwah. Rehearsed 19 October 2026 against tag `v1.0.0`.

> Preliminary decision support. Not facility attribution, regulatory accounting, detailed design or investment
> approval.

## The day before

1. Open PowerShell in `C:\Users\DELL\OneDrive\FAROS`.
2. Run the pre-flight. It must end with **GO**:

   ```powershell
   & $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m scripts.preflight --online --tests
   ```

3. Export three backup files from the app and keep them on the desktop: the D-01 synthetic report (`.md`), the
   D-01 public-view report (`.md`) and the national screening summary (`.md`).
4. Charge the laptop, and turn off Windows updates and notifications for the slot.

## Launch (10 minutes before)

With internet:

```powershell
& $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m streamlit run streamlit_app.py
```

Without internet, set the offline flag first (the map then draws without background tiles):

```powershell
$env:FAROS_OFFLINE = "1"; & $env:USERPROFILE\.venvs\faros-ng\Scripts\python.exe -m streamlit run streamlit_app.py
```

The browser opens at http://localhost:8501. Press F11 for full screen and set the sidebar mode to
**Public Screening**.

## Click path and expected numbers (about 12 minutes)

| # | Where | Say | Check on screen |
|---|---|---|---|
| 1 | Presentation mode · 1 The question | Satellites show where flaring is, not what it is | 476 sites, 259 detected in 2025, 6.60 bcm |
| 2 | Presentation mode · 2 Where to verify | Public data can rank *where to verify*, not *what to build*. Say the assumption out loud: most high-priority sites qualify through a small CNG package valued at an assumed USD 7/MMBtu | High 76 sites (65 %), medium 19 (3 %), cost-sensitive 10 (22 %), low 154 (11 %) |
| 3 | National screening, colour by Verification priority | The map is a verification plan, not an investment list | Cost-sensitive warning: tie-in breaks even at 18.1 vs 20 MUSD |
| 4 | Site assessment, largest site | One lineage caps confidence at 2. Attribution is indicative and the alternatives are listed | Lineage panel: 1 independent lineage, alternatives by distance |
| 5 | Presentation mode · 3 Same asset, two modes | Same asset, two answers. The refusal is the correct public result | Public view: "Economics blocked; these 3 confirmations are required" |
| 6 | Presentation mode · 4 Why refusal is right | No weighted score; safety is non-compensatory | Four bullets |
| 7 | Recovery scenario lab, mode **Synthetic Demonstration**, D-01 | Only routine flow reaches the economics | Gates all pass; routine 4.0 MMscfd |
| 8 | Same page, fuel-gas tab | Positive but sensitive, and only two inputs matter | NPV 4.8, IRR 18.7 %, break-even 2.30 MMscfd / $3.19; verify first: fuel value, capex |
| 9 | Monte Carlo toggle (synthetic only) | Probabilities only where the inputs are synthetic | P90 −2.4, P50 3.7, P10 10.3; P(NPV<0) 24 %; EVPI 0.60 |
| 10 | Case D-02 | One failed safety gate rejects whatever the NPV | "Rejected at the safety gate"; no NPV shown |
| 11 | Reporting reconciliation (synthetic) | Readiness for NUPRC Tier 2 (Q3 2026) and Tier 3 (Jan 2027) | 10 unit-years, 2 within tolerance, 8 need attention |
| 12 | Presentation mode · 6 Where the money is, then FAROS as a product | Value comes from recovered gas, verification spent where it counts, and reporting readiness. Never penalties | 90-day pilot table |

## If something goes wrong

| Problem | Do this |
|---|---|
| No internet | Restart with `FAROS_OFFLINE=1`, or turn on **Offline basemap** above the map. Every page works offline (tested) |
| Map looks blank | Turn on **Offline basemap**; the sites still plot |
| Earth Engine error on Methane context | Expected offline. The seasonal coverage chart comes from the local snapshot |
| App will not start | Run the pre-flight to see which check fails. Fall back to the exported `.md` reports |
| Wrong mode on screen | Change it in the sidebar. Values never cross modes, so nothing is lost |
| A number differs from this sheet | Re-run `python -m scripts.note_figures` and trust the engine output |

## Likely questions

* **Is D-01 Bonga?** No. D-01 is synthetic and is not any real facility. No operator data is used anywhere.
* **Why not use VIIRS Nightfire nightly data?** It needs an EOG licence that is still pending. The World Bank
  tracker already carries the VIIRS-derived annual volumes, so screening works. Nightly data would add
  within-year intermittency, and the adapter is built and waiting for the licence.
* **Can satellites measure a facility's flaring?** No. They give calibrated annual estimates. FAROS treats them as
  retrieved evidence and refuses to price recovery until an operator confirms duty, flow and safety.
* **Why is TROPOMI methane only context?** Its footprint is about 7 × 5.5 km, and over the Niger Delta about 1 %
  of cells have a valid retrieval in the wet season. It cannot attribute methane to a facility.
* **Do carbon credits or avoided penalties improve the case?** They are deliberately excluded. Value comes only
  from recovered gas sent to a verified destination.
* **What does "76 high-priority sites, 65 % of volume" rest on?** It is a shortlist of where to verify first, not recoverable gas. 71 of the 76 sites qualify through the small onshore CNG archetype (G-04), whose gas value of USD 7/MMBtu is a scenario assumption with no quoted source. The ranking holds down to USD 5/MMBtu (70 sites, 64 % of volume). Below that the CNG package no longer breaks even and high priority falls to 5 sites (7 % of volume). One generic package at each of the 76 sites would deliver about 12 % of the flaring observed there (48 of 413 MMscfd). The value can be changed live in the archetype editor on National screening.
* **Where do the costs come from?** They are register assumptions, editable in the app. Where a result depends on
  cost (shallow water), FAROS shows the break-even capex instead of hiding the assumption.
* **Why does gas-to-power fail?** At the regulated 2026 domestic base price (USD 2.18/MMBtu), a generic package
  would need about half its assumed capex to break even.
