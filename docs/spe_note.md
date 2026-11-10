# FAROS-NG: Evidence-Aware Screening of Flare-Gas Recovery Opportunities in Nigeria from Public Satellite Intelligence

**Oduduabasi Uwah**, Department of Petroleum and Gas Engineering, University of Lagos

*Two-page note in SPE paper format, November 2026. Figures reproduce with `python -m scripts.note_figures`
(engine 1.0.0, assumption register AR-2026-10-19, tag v1.0.2).*

> Preliminary decision support. Not facility attribution, regulatory accounting, detailed design or investment
> approval.

## Abstract

**Objectives/Scope.** Public satellite products locate and size gas flares, but a satellite estimate is not a
recovery case. FAROS-NG is an operator-neutral screening tool that turns public flare intelligence for Nigeria into
one of two outputs: screening economics for a recovery route, or a *justified refusal* listing the confirmations
needed before any value is claimed.

**Methods, Procedures, Process.** Site-level flare volumes from the World Bank 2026 Global Gas Flaring Tracker
(2012-2025) are combined with coverage-aware annual persistence and asset context inferred from ETOPO1 depth. Every
number carries an evidence class and a missingness state. Non-compensatory safety and verification gates, a
flare-duty gate that admits only routine flow, a closed flow balance and a route screen precede incremental
energy-basis economics.

**Results, Observations, Conclusions.** Nigeria has 476 catalogued flare sites. In 2025, 259 were detected,
flaring 6.60 bcm. Under generic, assumed recovery archetypes, 76 sites carrying 65 % of 2025 volume are *high
verification priority*, a ranking that depends on one unsourced gas value (see Results). For a synthetic deepwater
FPSO, the public view refuses to price recovery and names three confirmation groups. The synthetic view screens
positive but sensitive, with only two inputs able to change the decision.

**Novel/Additive Information.** Refusal is a first-class result, and verification budget is directed only to
inputs that can flip a decision.

## Method

Inputs are classed as verified, observed, retrieved, derived, inferred, assumed, scenario or synthetic, and a
result takes its weakest input's class. Missing values carry a reason and are never zero: the tracker's 2,475
Nigerian site-years with a value of 0 are read as non-detections. Three operating modes (public, sanitized
operator, synthetic) never exchange values. Persistence is detections divided by *valid* annual observations.
Asset context comes from the tracker's onshore/offshore label and ETOPO1 depth (Amante and Eakins 2009): 373 sites
are onshore, 91 in shallow water and 12 beyond 200 m. World Bank, NOSDRA and VIIRS Nightfire share VIIRS lineage
(Elvidge et al. 2016) and count as one confirmation. TROPOMI methane is regional context only: in June-September
1.0 % of onshore and 0.4 % of offshore cells over the Niger Delta have a valid retrieval.

Safety gates (safe bypass to flare, relief capacity, purge and pilot, oxygen ingress) are pass/unknown/fail. A fail
rejects the case whatever its NPV, and an unknown blocks economics. Only routine flow is eligible. Captured flow is

Q_cap = min(η_c · Q_routine, C_FGR, D / η_p), Q_del = η_p · Q_cap,

and annual value is delivered volume × (LHV_rec / LHV_ref) × fuel value, minus recovery power and OPEX. Regulatory
costs, avoided penalties and carbon credits are never included. For each uncertain input, FAROS reports whether a
value inside its range flips the sign of NPV. In public mode the same idea becomes a *verification priority*: the
share of a site's observed flaring that must be confirmed routine for the most favourable generic archetype to
break even.

## Results

**National verification priority (2025, assumed archetypes).**

| Context | High | Medium | Cost-sensitive | Low |
|---|---|---|---|---|
| Deepwater (> 200 m) | 5 sites, 483 Mm³ | 2 sites, 68 Mm³ | 0 | 4 sites, 35 Mm³ |
| Onshore | 71 sites, 3,783 Mm³ | 17 sites, 107 Mm³ | 0 | 99 sites, 145 Mm³ |
| Shallow water | 0 | 0 | 10 sites, 1,436 Mm³ | 51 sites, 544 Mm³ |

This is a shortlist of where to verify first, not recoverable gas. The 71 onshore sites qualify through a small
CNG skid (break-even 0.41 MMscfd) whose gas value, USD 7/MMBtu, is a scenario assumption with no quoted source. The
ranking holds down to USD 5/MMBtu (70 sites, 64 % of volume). Below that the skid no longer breaks even and high
priority falls to 5 sites (7 %). One generic package at each of the 76 sites would deliver about 12 % of the
flaring observed there. Onshore gas-to-power does not break even at the regulated 2026 domestic base price (USD
2.18/MMBtu; NMDPRA 2026). The shallow-water tie-in misses break-even at its assumed 20 MUSD but reaches it at 18.1
MUSD, so 10 sites are classed *cost-sensitive*: for them a cost estimate is worth more than a flare-duty survey.

**Synthetic deepwater FPSO (D-01).** In public mode FAROS returns *economics blocked* with three confirmation
groups: safety design, flare-duty split with routine flow basis, and destination. In synthetic mode, onboard
fuel-gas substitution screens *positive but sensitive*: NPV +4.8 MUSD at 10 %, IRR 18.7 %, payback 4.4 years,
break-even at 2.30 MMscfd routine flow or 3.19 USD/MMBtu. Stress cases (probability not assigned) span −15.9 to
+25.0 MUSD. Only fuel value and capex (threshold 16.8 MUSD) can flip the result inside their ranges, so they are
the only inputs worth paying to verify. The export tie-in stays negative even with every input favourable (−0.2
MUSD).

**Reporting reconciliation.** Reported annual volumes per de-identified unit are compared with tracker estimates
and classed as within tolerance, below, above, not detected or not reported. This shows where measurement effort
should go first under NUPRC's 2026 directive (Tier 3 by January 2027).

## Limitations

Tracker volumes are calibrated annual estimates without published site-level uncertainty, and annual persistence
cannot see intermittency within a year. Archetype costs and gas values are generic assumptions, and the
high-priority count is sensitive to the CNG value. Economics are screening level. All D-01 values are synthetic and
not calibrated to any facility.

## Conclusions

1. Public satellite intelligence is enough to rank *where to verify*, not *what to build*.
2. Treating refusal as a valid output, with named confirmations, keeps screening honest and actionable.
3. Decision thresholds focus verification budgets on the few inputs that can change a decision.

## Data credits

World Bank Global Flaring and Methane Reduction Partnership and the Payne Institute Earth Observation Group
(Global Gas Flaring Tracker, 2026 release); Copernicus Sentinel-5P; ECMWF ERA5; NOAA ETOPO1; Google Earth Engine.

## References

Amante, C. and Eakins, B.W. 2009. ETOPO1 1 Arc-Minute Global Relief Model: Procedures, Data Sources and
Analysis. NOAA Technical Memorandum NESDIS NGDC-24. https://doi.org/10.7289/V5C8276M.

Elvidge, C.D., Zhizhin, M., Baugh, K., Hsu, F.-C., and Ghosh, T. 2016. Methods for Global Survey of Natural Gas
Flaring from Visible Infrared Imaging Radiometer Suite Data. *Energies* **9** (1): 14.
https://doi.org/10.3390/en9010014.

NMDPRA. 2026. Domestic Base Price and Wholesale Pricing Framework for Natural Gas for the Strategic Sectors
(effective 1 April 2026). As summarised in Mondaq, https://www.mondaq.com/nigeria/oil-gas-electricity/1769114/.

NUPRC. 2026. Directive on Implementing Standardized Templates and Transitioning to Measurement-Based Methane and
GHG Reporting. Nigerian Upstream Petroleum Regulatory Commission, 11 April 2026.

World Bank. 2026. *Global Gas Flaring Tracker* (23 June 2026) and dataset *2012-2025 Flare Volume Estimates by
Individual Flare Location*. Washington, DC: Global Flaring and Methane Reduction Partnership. Downloaded 15 October
2026.
