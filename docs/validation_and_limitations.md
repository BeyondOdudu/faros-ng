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
* **UI**: Streamlit AppTest checks that economics never render when blocked or rejected.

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
