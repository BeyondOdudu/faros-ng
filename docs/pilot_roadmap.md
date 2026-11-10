# 90-day operator pilot roadmap

Author: Oduduabasi Uwah. FAROS-NG is preliminary decision support: not facility attribution, regulatory
accounting, detailed design or investment approval.

## Objective

Within 90 days, show an operator where verification and measurement spend can change a flare-recovery decision,
and give an independent check of reported flaring against public satellite estimates ahead of NUPRC Tier 3
(January 2027).

## Phases

| Days | Work | Operator provides | FAROS output | Decision gate |
|---|---|---|---|---|
| 0-15 | Confidentiality agreement; agree de-identification rules and deny-list; install on operator hardware | NDA; list of reporting units (codes only) | Private deployment, audit log on | Data-handling plan signed off |
| 0-30 | Public screen of the operator's area: persistence, coverage, lineage, inferred context, verification priority | None | Candidate shortlist with priority, coverage and lineage per site | Pick 2-3 candidates |
| 15-45 | Reporting reconciliation: reported annual volumes per unit, linked to public site IDs | Reported volumes (de-identified), site links | Reconciliation note: units within tolerance, below, above, not detected | Agree which units get Tier 2/3 measurement first |
| 31-60 | Sanitized operator review of the 2-3 candidates | Flare-duty split, metered routine flow, safety-design confirmations, destination constraints | Gate outcomes, route screen, admitted routes, or a justified refusal | Refusals closed out, or routes admitted |
| 61-90 | Scenario economics and value of information for admitted routes | Cost estimates (Class 5/4), fuel or netback value basis | Screening economics, decision thresholds, verification priorities, exportable reports with run_id | Fund verification only where it can change the decision |

## Before a paid pilot

Commercial use needs commercial data licences. The Earth Engine project used for this build is registered for
noncommercial use, and the VIIRS Nightfire licence applied for is academic. Days 0-15 therefore include putting
commercial licences in place and confirming the terms of every data source.

## What success looks like

* Every result traces to a run_id (datasets, inputs, assumption and engine versions).
* Verification spend is concentrated on inputs that can flip a screening result inside their range.
* The reconciliation note names which reporting units need measurement attention first.
* Refusals are documented with the confirmations that would lift them.

## What the pilot will not do

Claim facility-level measurement from satellites, attribute methane to a facility from TROPOMI, value penalties
or carbon credits, or recommend an investment.

## Resourcing (indicative)

One FAROS analyst; an operator focal point (facilities or flare engineer) for 2-4 hours a week; read-only access
to flare metering summaries and reported volumes.
