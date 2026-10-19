# FAROS-NG: Evidence-Aware Screening of Flare-Gas Recovery Opportunities in Nigeria from Public Satellite Intelligence

**Oduduabasi Uwah**, Department of Petroleum and Gas Engineering, University of Lagos

*Draft note in SPE paper format, October 2026. Figures reproduce with `python -m scripts.note_figures`
(engine 1.0.0, assumption register AR-2026-10-19, tag v1.0.0).*

> Preliminary decision support. Not facility attribution, regulatory accounting, detailed design or investment
> approval.

## Abstract

**Objectives/Scope.** Public satellite products now locate and size gas flares worldwide, but a satellite
estimate is not a recovery case. This note describes FAROS-NG, an operator-neutral screening tool that turns public
flare intelligence for Nigeria into one of two outputs: screening economics for a recovery route, or a *justified
refusal* that lists the confirmations needed before any value can be claimed.

**Methods, Procedures, Process.** Site-level flare volumes from the World Bank 2026 Global Gas Flaring Tracker
(2012-2025) are combined with coverage-aware annual persistence, inferred asset context (ETOPO1 depth) and regional
methane context (Sentinel-5P TROPOMI, ERA5 wind). Every number carries an evidence class and an explicit
missingness state. A governing chain applies tri-state, non-compensatory safety and verification gates, a
flare-duty gate that admits only routine flow, a closed flow balance, a route screen with stable reason codes, and
incremental energy-basis economics. Value of information is reported as decision thresholds.

**Results, Observations, Conclusions.** Nigeria has 476 catalogued flare sites. In 2025, 259 were detected,
flaring 6.60 bcm. Under generic, register-assumed recovery archetypes, 76 detected sites carrying 65 % of 2025
volume are *high verification priority*: confirming that at most half of their observed flaring is routine would
put a generic package at break-even. For a synthetic deepwater FPSO, the public view refuses to price recovery,
naming three confirmation groups. The synthetic view gives a positive but sensitive screen in which only two
inputs can change the decision.

**Novel/Additive Information.** Refusal is treated as a first-class result. Verification budget is directed only
to inputs that can flip a decision. The tool also offers an independent reconciliation layer for NUPRC's move to
measurement-based methane reporting.

## Introduction

Satellite flare detection (VIIRS) and the World Bank tracker make flaring visible at site level (Elvidge et al.
2016; World Bank 2026). Turning visibility into recovered gas needs facts that satellites cannot see: whether the
flaring is routine or relief, whether recovery keeps a safe path to flare, and whether a destination exists. Tools
that jump from a satellite volume to an NPV hide these gaps. FAROS-NG is built the other way round: it states what
public evidence can and cannot support, and it is designed to refuse.

## Method

**Evidence and missingness.** Inputs are classed as verified, observed, retrieved, derived, inferred, assumed,
scenario or synthetic. A computed result takes its weakest input's class and is at best *derived*. Missing values
carry a reason (e.g. *not detected during valid observation*, *not calculated*) and are never zero. In the 2026
tracker, 2,475 Nigerian site-years carry a value of 0; FAROS reads these as non-detections, not as zero flow.
Three operating modes (public, sanitized operator, synthetic) never exchange values silently.

**Public screening.** Persistence is detections divided by *valid* annual observations, with coverage shown
separately. Asset context is inferred from the tracker's onshore/offshore label and ETOPO1 depth (Amante and
Eakins 2009). Of 103 offshore sites, 12 lie beyond 200 m water depth and 91 in shallow water; 33 offshore-labelled
sites sit at or above sea level on the 1.8 km grid and are flagged, not relabelled. World Bank, NOSDRA and VIIRS
Nightfire share VIIRS lineage and count as one confirmation.

**Methane context.** TROPOMI XCH4 (Veefkind et al. 2012; Lorente et al. 2021) via Earth Engine (Gorelick et al.
2017) is used only as regional context: never for facility attribution, never to raise attribution confidence.
Over the Niger Delta, the share of 1.1 km processing cells with at least one valid retrieval was 42 % onshore and
11 % offshore in December-February, against 1.0 % and 0.4 % in June-September.

**Governing chain.** Safety gates (safe bypass to flare, relief capacity, purge and pilot, oxygen ingress) are
pass/unknown/fail. A fail rejects the case whatever its NPV, and an unknown blocks economics. Only routine flow is
eligible: maintenance is a separate scenario, and upset, emergency, purge and pilot flows are excluded. Captured
flow is

Q_cap = min(η_c · Q_routine, C_FGR, D / η_p), Q_del = η_p · Q_cap,

and routine flow = delivered + unrecovered + conditioning reject, closing to 1e-9. Annual value is delivered volume
× (LHV_rec / LHV_ref) × reference energy × fuel value, minus recovery power and OPEX, with one benefit basis per
molecule. Regulatory costs, avoided penalties and carbon credits are never included. Low-pressure flare-gas
recovery is an enabler, never a ranked destination.

**Value of information.** For each uncertain input, FAROS asks whether a value inside its stated range flips the
sign of NPV, and at what value. In public mode the same idea becomes a *verification priority*: the share of a
site's observed flaring that would need to be confirmed routine for the most favourable generic archetype to break
even. Monte Carlo (triangular inputs, Gaussian-copula correlations, fixed seed) is allowed only in synthetic mode.

## Results

**National verification priority (2025, register-assumed archetypes).**

| Context | High | Medium | Cost-sensitive | Low |
|---|---|---|---|---|
| Deepwater (> 200 m) | 5 sites, 483 Mm³ | 2 sites, 68 Mm³ | 0 | 4 sites, 35 Mm³ |
| Onshore | 71 sites, 3,783 Mm³ | 17 sites, 107 Mm³ | 0 | 99 sites, 145 Mm³ |
| Shallow water | 0 | 0 | 10 sites, 1,436 Mm³ | 51 sites, 544 Mm³ |

The deepwater fuel-gas archetype breaks even at 2.30 MMscfd of routine flow and the small onshore CNG skid at 0.41
MMscfd. Onshore gas-to-power does not break even at the regulated 2026 domestic base price for power (USD
2.18/MMBtu; NMDPRA, reported) unless its capex halves. The shallow-water tie-in misses break-even at its assumed 20
MUSD but would break even at 18.1 MUSD. The 10 shallow-water sites large and persistent enough to fill it are
therefore classed *cost-sensitive*: for them a cost estimate is worth more than a flare-duty survey. This turns a
missing cost benchmark into a stated threshold instead of a hidden assumption.

**Synthetic deepwater FPSO (D-01).** In public mode FAROS returns *economics blocked* with three confirmation
groups: safety design, flare-duty split with routine flow basis, and destination availability. In synthetic mode,
onboard fuel-gas substitution screens *positive but sensitive*: NPV +4.8 MUSD at 10 %, IRR 18.7 %, payback 4.4
years, break-even 2.30 MMscfd routine flow or 3.19 USD/MMBtu fuel value. Stress cases (probability not assigned)
span −15.9 to +25.0 MUSD. Only fuel value (threshold 3.19 USD/MMBtu) and capex (16.8 MUSD) can flip the result
inside their ranges, so they are the only inputs worth paying to verify. The export tie-in stays negative even with
every input at its favourable value (−0.2 MUSD), so verification spent on it cannot change the decision. The
synthetic Monte Carlo gives P90/P50/P10 of −2.4/3.7/10.3 MUSD, P(NPV < 0) of 24 % and EVPI of 0.60 MUSD, of which
0.38 MUSD comes from fuel value. The illustrative CO₂-only ledger shows 53,900 t/yr avoided.

**Reporting reconciliation.** Reported annual volumes per de-identified unit are compared with the sum of tracker
estimates for the public sites the operator links to that unit. Units are classed as within tolerance (±30 %,
assumed), reported below satellite, reported above satellite, not detected, or not reported. The tool does not
decide which number is right. It shows where Tier 2/3 measurement attention should go first under NUPRC's April
2026 directive (Tier 2 from Q3 2026, Tier 3 by January 2027).

## Discussion and limitations

Tracker volumes are calibrated annual estimates without published site-level uncertainty. Annual persistence cannot
see intermittency within a year until nightly VIIRS Nightfire data is licensed. Archetype costs are generic, editable
assumptions. The priority map shows where verification could matter, not where recovery is economic. TROPOMI is
almost unusable in the wet season. All D-01 values are synthetic and not calibrated to any facility.

## Conclusions

1. Public satellite intelligence is enough to rank *where to verify*, not *what to build*.
2. Treating refusal as a valid output, with named confirmations, keeps screening honest and actionable.
3. Decision thresholds focus verification budgets on the few inputs that can change a decision.
4. The same evidence layer supports independent reconciliation for measurement-based methane reporting.

## Acknowledgements and data credits

World Bank Global Flaring and Methane Reduction Partnership and the Payne Institute Earth Observation Group
(Global Gas Flaring Tracker, 2026 release); Copernicus Sentinel-5P; ECMWF ERA5; NOAA ETOPO1; Google Earth Engine.

## References

Amante, C. and Eakins, B.W. 2009. ETOPO1 1 Arc-Minute Global Relief Model: Procedures, Data Sources and
Analysis. NOAA Technical Memorandum NESDIS NGDC-24. https://doi.org/10.7289/V5C8276M.

Elvidge, C.D., Zhizhin, M., Baugh, K., Hsu, F.-C., and Ghosh, T. 2016. Methods for Global Survey of Natural Gas
Flaring from Visible Infrared Imaging Radiometer Suite Data. *Energies* **9** (1): 14.
https://doi.org/10.3390/en9010014.

Gorelick, N., Hancher, M., Dixon, M., Ilyushchenko, S., Thau, D., and Moore, R. 2017. Google Earth Engine:
Planetary-Scale Geospatial Analysis for Everyone. *Remote Sensing of Environment* **202**: 18-27.
https://doi.org/10.1016/j.rse.2017.06.031.

Hersbach, H., Bell, B., Berrisford, P., et al. 2020. The ERA5 Global Reanalysis. *Quarterly Journal of the Royal
Meteorological Society* **146** (730): 1999-2049. https://doi.org/10.1002/qj.3803.

IPCC. 2006. *2006 IPCC Guidelines for National Greenhouse Gas Inventories*, Volume 2: Energy, Chapter 1. Hayama:
IGES.

Lorente, A., Borsdorff, T., Butz, A., et al. 2021. Methane Retrieved from TROPOMI: Improvement of the Data Product
and Validation of the First 2 Years of Measurements. *Atmospheric Measurement Techniques* **14**: 665-684.
https://doi.org/10.5194/amt-14-665-2021.

NMDPRA. 2026. Domestic Base Price and Wholesale Pricing Framework for Natural Gas for the Strategic Sectors
(effective 1 April 2026). Nigerian Midstream and Downstream Petroleum Regulatory Authority. As summarised in
Mondaq, https://www.mondaq.com/nigeria/oil-gas-electricity/1769114/.

NUPRC. 2026. Directive on Implementing Standardized Templates and Transitioning to Measurement-Based Methane and
GHG Reporting. Nigerian Upstream Petroleum Regulatory Commission, 11 April 2026.

Veefkind, J.P., Aben, I., McMullan, K., et al. 2012. TROPOMI on the ESA Sentinel-5 Precursor: A GMES Mission for
Global Observations of the Atmospheric Composition for Climate, Air Quality and Ozone Layer Applications. *Remote
Sensing of Environment* **120**: 70-83. https://doi.org/10.1016/j.rse.2011.09.027.

World Bank. 2026. *Global Gas Flaring Tracker* (23 June 2026) and dataset *2012-2025 Flare Volume Estimates by
Individual Flare Location*. Washington, DC: Global Flaring and Methane Reduction Partnership. Downloaded 15 October
2026, SHA-256 8b6052d23c09584d5964d6549026961b5ee8529b9b882edb4073fd6e9bc40354.

Zhizhin, M., Elvidge, C.D., Sparks, T., Ghosh, T., Bazilian, M., and Hsu, F.-C. 2025. An Improved Calibration for
Satellite Estimation of Flared Gas Volumes from VIIRS Nighttime Data. *Energies* **18** (17): 4765.
https://doi.org/10.3390/en18174765.
