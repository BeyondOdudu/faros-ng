"""Illustrative CO2-only emissions ledger (baseline minus project).

Baseline: captured gas would have been flared.
Project:  conditioning reject still flared + CO2 from recovery power.
The delivered gas displaces another fuel that would also have been burned, so
its combustion is neither charged nor credited (one benefit basis per molecule).
Methane slip from incomplete flare combustion is excluded here (CO2-only).

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from .economics import DAYS_PER_YEAR, captured_delivered

EF_CO2_T_PER_MMBTU = 56.1e-3 * 1.055056  # IPCC 2006 default natural gas 56.1 tCO2/TJ (NCV) -> t/MMBtu
FLARE_COMBUSTION_EFFICIENCY = 0.98  # assumed; documented in the assumption register
POWER_EF_T_PER_MWH = 0.55  # assumed simple-cycle gas-turbine generation on the facility
CARBON_CREDIT_ELIGIBILITY = "not_assessed"


def crf(rate: float, years: int) -> float:
    if rate == 0:
        return 1.0 / years
    return rate * (1 + rate) ** years / ((1 + rate) ** years - 1)


def emissions_ledger(p: dict, npv_musd: float | None = None, power_mwh: float | None = None) -> dict:
    q_cap, q_del, _ = captured_delivered(p)
    av = p["availability"]
    lhv = p["lhv_recovered"]
    to_t = lambda q: q * DAYS_PER_YEAR * av * lhv * EF_CO2_T_PER_MMBTU * FLARE_COMBUSTION_EFFICIENCY  # noqa: E731
    baseline = to_t(q_cap)
    reject = to_t(q_cap - q_del)
    if power_mwh is None:
        power_mwh = p["power_kw_per_mmscfd"] * q_cap * 8760.0 * av / 1000.0
    power = power_mwh * POWER_EF_T_PER_MWH
    project = reject + power
    net = baseline - project
    out = {
        "baseline_tco2_per_year": baseline,
        "project_tco2_per_year": project,
        "project_reject_flared_tco2": reject,
        "project_recovery_power_tco2": power,
        "net_co2_avoided_t_per_year": net,
        "basis": "illustrative CO2-only",
        "carbon_credit_eligibility": CARBON_CREDIT_ELIGIBILITY,
        "abatement_cost_usd_per_t": None,
    }
    if npv_musd is not None and net > 0:
        eav = npv_musd * crf(p["discount_rate"], int(round(p["life_years"])))  # MUSD/yr
        out["abatement_cost_usd_per_t"] = -eav * 1e6 / net  # negative = net saving per tonne
    return out
