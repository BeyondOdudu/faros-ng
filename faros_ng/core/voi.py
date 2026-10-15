"""Value of information without assigned probabilities: decision-switching thresholds.

For each uncertain input we ask one question: inside its stated range, can it
change the screening decision (the sign of NPV)? If yes, confirming it is worth
paying for. If no, verification money spent on it cannot change the decision.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from .economics import PARAM_UNITS, npv_of, solve_root

VERIFICATION_ACTION = {
    "q_routine": "Metered or reconciled routine flare flow (flare-duty split)",
    "capture_efficiency": "Flare-header pressure and composition survey; vendor capture estimate",
    "fgr_capacity": "Recovery package sizing study",
    "demand": "Destination demand / acceptance confirmation",
    "conditioning_efficiency": "Gas analysis and conditioning study",
    "availability": "Reliability data for comparable recovery packages",
    "lhv_recovered": "Flare-gas composition analysis",
    "fuel_value": "Netback or fuel-displacement value agreement",
    "power_kw_per_mmscfd": "Compression power estimate",
    "power_cost": "Facility power cost basis",
    "opex": "OPEX estimate for the recovery package",
    "capex": "Class 4 cost estimate",
    "discount_rate": "Corporate hurdle rate (a policy choice, not verifiable)",
}

COULD_CHANGE = "could_change_decision"
NO_CHANGE = "no_change_within_range"


def decision_thresholds(p: dict, ranges: dict[str, tuple[float, float]]) -> list[dict]:
    base = npv_of(p)
    rows = []
    for k, (adverse, favourable) in ranges.items():
        lo, hi = sorted((adverse, favourable))
        f = lambda x, k=k: npv_of({**p, k: x})  # noqa: E731
        n_adv, n_fav = f(adverse), f(favourable)
        threshold = solve_root(f, lo, hi)
        status = COULD_CHANGE if threshold is not None else NO_CHANGE
        rows.append({
            "parameter": k,
            "unit": PARAM_UNITS.get(k, ""),
            "base_value": p[k],
            "adverse_value": adverse,
            "favourable_value": favourable,
            "decision_threshold": threshold,  # value at which NPV = 0, inside the range
            "npv_at_adverse": n_adv,
            "npv_at_favourable": n_fav,
            "swing": abs(n_fav - n_adv),
            "status": status,
            "verification_action": VERIFICATION_ACTION.get(k, "Confirm input"),
            "base_npv": base,
        })
    rows.sort(key=lambda r: (r["status"] != COULD_CHANGE, -r["swing"]))
    return rows


def verification_priorities(rows: list[dict]) -> list[str]:
    """Inputs worth verifying first: those that can flip the decision, largest swing first."""
    return [r["parameter"] for r in rows if r["status"] == COULD_CHANGE and r["parameter"] != "discount_rate"]
