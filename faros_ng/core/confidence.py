"""Claim-specific confidence (0-3) for a flare site from public evidence.

0 = no support, 1 = indicative, 2 = supported by one lineage, 3 = independently confirmed.
A single lineage (World Bank, NOSDRA and VNF are all VIIRS) can never reach 3.
TROPOMI never contributes to attribution confidence.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from dataclasses import dataclass

M3_TO_SCF = 35.3147


def mm3_per_year_to_mmscfd(v: float) -> float:
    return v * M3_TO_SCF / 365.0


@dataclass
class Claim:
    claim: str
    score: int
    evidence: str
    basis: str
    to_raise: str


def independent_lineages(sources: list[dict]) -> int:
    return len({s["lineage_group"] for s in sources if s.get("available", True)})


def assess_site(latest_value: float | None, persistence: float | None, coverage: float,
                has_label: bool, lineages: int) -> list[Claim]:
    cap = 3 if lineages >= 2 else 2
    out = []
    if latest_value is None:
        exists = 0
    elif persistence is not None and persistence >= 0.6:
        exists = min(2, cap)
    else:
        exists = 1
    out.append(Claim("A flare exists at this location", exists, "retrieved",
                     "World Bank 2026 site estimate (VIIRS lineage)",
                     "Independent lineage (operator record or site observation) to reach 3"))
    if persistence is None or coverage < 0.6:
        pers = 0
    else:
        pers = 2 if persistence >= 0.8 else 1
    out.append(Claim("Flaring is persistent", min(pers, cap), "derived",
                     f"Annual persistence {persistence if persistence is not None else 'not_calculated'} "
                     f"with coverage {coverage:.0%}", "Nightly VNF profile (licence pending) or operator records"))
    out.append(Claim("Volume is of the stated order", 1 if latest_value is not None else 0, "retrieved",
                     "Satellite calibration to country totals; site-level uncertainty not published",
                     "Metered or reconciled flare volumes"))
    out.append(Claim("Flare duty is routine", 0, "not_available",
                     "Duty is not observable from public data",
                     "Operator flare-duty split (routine / maintenance / upset / emergency / purge / pilot)"))
    out.append(Claim("Attributed to the labelled asset/operator", 1 if has_label else 0, "inferred",
                     "Tracker source label; proximity is not attribution",
                     "Operator confirmation of the asset served by this flare"))
    return out
