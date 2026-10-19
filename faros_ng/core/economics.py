"""Incremental screening economics on an energy-based value bridge.

    E_del   [MMBtu/yr] = V_del [MMscf/yr] x (LHV_rec / LHV_ref) x LHV_ref [Btu/scf]
    Value   [USD/yr]   = E_del x fuel value [USD/MMBtu]       (one benefit basis per molecule)
    Power   [USD/yr]   = k_power [kW per MMscfd captured] x Q_cap x 8760 x availability / 1000 x c_power
    Net     [USD/yr]   = Value - Power - OPEX

No regulatory cost, avoided penalty or carbon credit is ever included.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from enum import Enum
from typing import Callable

from pydantic import BaseModel

REGULATORY_COST_INCLUDED = False
CARBON_CREDIT_INCLUDED = False
HOURS_PER_YEAR = 8760.0
DAYS_PER_YEAR = 365.0
STRESS_NOTE = "Stress cases: probability not assigned."
CONVENTION_NOTE = ("Low / base / high are deterministic stress cases with no probability. P90 / P50 / P10 "
                   "(petroleum convention: P90 = low) appear only in the synthetic Monte Carlo.")


class EconLabel(str, Enum):
    BLOCKED = "economics_blocked"
    POSITIVE = "economic_screen_positive"
    NEGATIVE = "economic_screen_negative"
    POSITIVE_BUT_SENSITIVE = "economic_screen_positive_but_sensitive"


# Flat parameter vector used by every economic function (so tornado and break-even are exact re-runs).
PARAM_UNITS = {
    "q_routine": "MMscfd",
    "capture_efficiency": "fraction",
    "fgr_capacity": "MMscfd",
    "demand": "MMscfd",
    "conditioning_efficiency": "fraction",
    "availability": "fraction",
    "lhv_recovered": "Btu/scf",
    "lhv_reference": "Btu/scf",
    "fuel_value": "USD/MMBtu",
    "power_kw_per_mmscfd": "kW per MMscfd",
    "power_cost": "USD/MWh",
    "opex": "MUSD/yr",
    "capex": "MUSD",
    "discount_rate": "fraction",
    "life_years": "years",
}


def captured_delivered(p: dict) -> tuple[float, float, str]:
    cands = {
        "capture_efficiency": p["capture_efficiency"] * p["q_routine"],
        "fgr_capacity": p["fgr_capacity"],
        "destination_demand": p["demand"] / p["conditioning_efficiency"],
    }
    ctl = min(cands, key=cands.get)
    q_cap = max(0.0, cands[ctl])
    return q_cap, p["conditioning_efficiency"] * q_cap, ctl


def value_bridge(p: dict) -> dict:
    q_cap, q_del, ctl = captured_delivered(p)
    v_del = q_del * DAYS_PER_YEAR * p["availability"]  # MMscf/yr, availability applied once
    ratio = p["lhv_recovered"] / p["lhv_reference"]
    v_ref_eq = v_del * ratio  # MMscf/yr of reference-gas equivalent
    e_del = v_ref_eq * p["lhv_reference"]  # MMBtu/yr  (1 MMscf x 1 Btu/scf = 1 MMBtu)
    gross = e_del * p["fuel_value"] / 1e6  # MUSD/yr
    mwh = p["power_kw_per_mmscfd"] * q_cap * HOURS_PER_YEAR * p["availability"] / 1000.0
    power = mwh * p["power_cost"] / 1e6
    net = gross - power - p["opex"]
    return {
        "q_captured_mmscfd": q_cap,
        "q_delivered_mmscfd": q_del,
        "controlling_constraint": ctl,
        "annual_delivered_mmscf": v_del,
        "lhv_ratio": ratio,
        "reference_equivalent_mmscf": v_ref_eq,
        "energy_mmbtu": e_del,
        "gross_value_musd": gross,
        "recovery_power_mwh": mwh,
        "recovery_power_cost_musd": power,
        "opex_musd": p["opex"],
        "net_annual_musd": net,
    }


def cashflows(p: dict) -> list[float]:
    life = int(round(p["life_years"]))
    net = value_bridge(p)["net_annual_musd"]
    return [-p["capex"]] + [net] * life


def npv(rate: float, cfs: list[float]) -> float:
    return sum(cf / (1.0 + rate) ** t for t, cf in enumerate(cfs))


def irr(cfs: list[float], lo: float = -0.99, hi: float = 10.0, tol: float = 1e-7) -> float | None:
    f_lo, f_hi = npv(lo, cfs), npv(hi, cfs)
    if f_lo * f_hi > 0:
        return None  # no sign change: IRR undefined in range
    for _ in range(300):
        mid = (lo + hi) / 2
        f_mid = npv(mid, cfs)
        if abs(f_mid) < tol:
            return mid
        if f_lo * f_mid < 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def payback_years(cfs: list[float]) -> float | None:
    cum = cfs[0]
    for t in range(1, len(cfs)):
        if cfs[t] > 0 and cum + cfs[t] >= 0:
            return t - 1 + (-cum) / cfs[t]
        cum += cfs[t]
    return None


def npv_of(p: dict) -> float:
    return npv(p["discount_rate"], cashflows(p))


def _solve(f: Callable[[float], float], lo: float, hi: float, tol: float = 1e-6) -> float | None:
    f_lo, f_hi = f(lo), f(hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = f(mid)
        if abs(hi - lo) < tol:
            break
        if f_lo * f_mid <= 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


solve_root = _solve


def break_even_flow(p: dict, hi_factor: float = 20.0) -> float | None:
    """Routine flow (MMscfd) at which NPV = 0, or None if not reached (e.g. capacity-limited)."""
    return _solve(lambda q: npv_of({**p, "q_routine": q}), 0.0, max(p["q_routine"], 1e-6) * hi_factor)


def break_even_price(p: dict) -> float | None:
    return _solve(lambda x: npv_of({**p, "fuel_value": x}), 0.0, 1000.0)


def tornado(p: dict, ranges: dict[str, tuple[float, float]]) -> list[dict]:
    """One-way sensitivity: each parameter moved alone to its low and high value."""
    base = npv_of(p)
    rows = []
    for k, (lo, hi) in ranges.items():
        n_lo, n_hi = npv_of({**p, k: lo}), npv_of({**p, k: hi})
        rows.append({"parameter": k, "unit": PARAM_UNITS.get(k, ""), "low_value": lo, "high_value": hi,
                     "npv_at_low": n_lo, "npv_at_high": n_hi, "base_npv": base,
                     "swing": abs(n_hi - n_lo)})
    return sorted(rows, key=lambda r: r["swing"], reverse=True)


def stress_cases(p: dict, ranges: dict[str, tuple[float, float]]) -> dict[str, dict]:
    """Low / base / high stress cases (no probability). Each range is (adverse value, favourable value)."""
    low = {**p, **{k: v[0] for k, v in ranges.items()}}
    high = {**p, **{k: v[1] for k, v in ranges.items()}}
    out = {}
    for name, label, q in (("low", "Low", low), ("base", "Base", p), ("high", "High", high)):
        cfs = cashflows(q)
        out[name] = {"label": label, "npv_musd": npv(q["discount_rate"], cfs), "irr": irr(cfs),
                     "payback_years": payback_years(cfs), "note": STRESS_NOTE}
    return out


def evaluate_economics(p: dict, ranges: dict[str, tuple[float, float]]) -> dict:
    cfs = cashflows(p)
    base_npv = npv(p["discount_rate"], cfs)
    torn = tornado(p, ranges)
    stress = stress_cases(p, ranges)
    if base_npv <= 0:
        label = EconLabel.NEGATIVE
    elif stress["low"]["npv_musd"] < 0 or any(min(r["npv_at_low"], r["npv_at_high"]) < 0 for r in torn):
        label = EconLabel.POSITIVE_BUT_SENSITIVE
    else:
        label = EconLabel.POSITIVE
    return {
        "label": label.value,
        "bridge": value_bridge(p),
        "cashflows_musd": cfs,
        "npv_musd": base_npv,
        "irr": irr(cfs),
        "payback_years": payback_years(cfs),
        "break_even_flow_mmscfd": break_even_flow(p),
        "break_even_fuel_value_usd_mmbtu": break_even_price(p),
        "tornado": torn,
        "stress": stress,
        "regulatory_cost_included": REGULATORY_COST_INCLUDED,
        "carbon_credit_included": CARBON_CREDIT_INCLUDED,
        "notes": [STRESS_NOTE, CONVENTION_NOTE],
    }
