# Validation and limitations

Author: Oduduabasi Uwah.

## Validation in place

* **Equations**: the value bridge, NPV, IRR (NPV at IRR ≈ 0), payback, break-even flow and price (NPV ≈ 0 at the
  solution) and the emissions ledger (net = baseline − project) all have unit tests.
* **Flow balance**: routine = delivered + unrecovered + conditioning reject closes to 1e-9. The controlling
  constraint is tested for each of the three limits, and availability is applied exactly once.
* **Gates**: D-02 (safety fail) is rejected whatever its NPV. D-03 (unknown duty) ranks no route. The public view
  of D-01 returns a three-group justified refusal.
* **Guards**: missing values raise instead of becoming 0. Synthetic values cannot overwrite public ones. No
  regulatory cost, avoided penalty or carbon credit is counted. The enabler is never ranked. The LP always keeps a
  residual safe-disposal term.
* **UI**: Streamlit AppTest checks that economics never render when blocked or rejected, that every page renders
  in all three modes, and that Monte Carlo appears only in synthetic mode.
* **Value of information**: NPV at each reported threshold is ≈ 0 and the threshold lies inside its range. Inputs
  marked `no_change_within_range` keep the NPV sign at both ends.
* **Monte Carlo**: refused outside synthetic mode, reproducible with the fixed seed, P90 ≤ P50 ≤ P10, EVPI and
  EVPPI ≥ 0.
* **Operator upload**: unknown keys, synthetic values, names, coordinates and licence numbers are refused. The
  template round-trips and is blocked until filled. Exports carry the banner, mode, run_id and credit.
* **Verification priority**: archetype break-evens give NPV ≈ 0; the deepwater archetype reproduces D-01's
  break-even exactly; non-detections and low coverage are `not_assessed`, never low by default; edits turn
  evidence to `scenario`.
* **Reconciliation**: every status is tested; a satellite non-detection is never summed as zero; uploads with
  identifying unit IDs, extra columns, unknown site IDs or synthetic evidence are refused.
* **Attribution alternatives**: ordered by geodesic distance, capped at 3 within 25 km, never selected; the site
  itself is excluded so its own label is never self-confirming; placeholder labels removed. Across all 476 sites:
  304 of 418 labelled sites have their label carried by a nearby flare, all 57 unlabelled sites get alternatives,
  and 11 sites have no labelled neighbour within 25 km.
* **Maintenance scenario**: uses only spare capacity and headroom, missing maintenance flow is `not_calculated`,
  and routine economics are unchanged by it.

## Known limitations

* World Bank site volumes are calibrated satellite estimates, and site-level uncertainty is not published. They
  are annual, so nightly persistence is not derived from them.
* The tracker lists every catalogued site-year from 2012 to 2025. A value of 0 (2,475 Nigerian site-years) is coded
  `not_detected_during_valid_observation`, not zero flow. Annual persistence cannot see intermittency within a
  year until VNF nightly data is licensed.
* TROPOMI is unusable in the wet season (about 1 % of cells have a valid retrieval) and sparse offshore.
* The land/sea split for coverage reporting uses ETOPO1 elevation, which is approximate in mangrove areas.
* Economics are screening level (±40-50 %). The stress cases have no assigned probabilities.
* D-01 is synthetic and is not calibrated to any real facility.
* Archetype costs are generic assumptions. Shallow-water priority in particular depends on them.
* The high-priority count depends on one unsourced value. 71 of the 76 high-priority sites (2025) qualify through
  the small onshore CNG archetype at an assumed USD 7/MMBtu. The count holds down to USD 5/MMBtu (70 sites, 64 %
  of volume) and falls to 5 sites (7 %) below that. It ranks where to verify first; it is not recoverable gas.
* Neighbouring labels show which fields' flares sit nearby, not which facility a flare serves.
* Gas-to-power uses the NMDPRA 2026 domestic base price taken from secondary summaries of the circular.
* In all demo cases routine flow already fills the destination, so the maintenance scenario adds nothing.
