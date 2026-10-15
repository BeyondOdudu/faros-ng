"""Maintenance flaring as a separate scenario. Never blended into routine economics.

Question answered: if the recovery package admitted for routine flow also took maintenance flaring whenever it
had spare capacity, what would that add? It uses only capacity and destination headroom left after routine flow,
adds no capex, and is evidence class `scenario`. It holds only if maintenance events happen while the recovery
package is running: blowdowns of the recovery compressor itself cannot be recovered by it.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from .economics import DAYS_PER_YEAR, HOURS_PER_YEAR, captured_delivered, npv
from .schemas import Quantity

CAVEAT = ("Scenario only: valid if maintenance flaring occurs while the recovery package is available. "
          "Not added to routine economics; no extra capex assumed.")


def maintenance_scenario(p: dict, q_maint: Quantity) -> dict:
    if not q_maint.is_present:
        return {"status": "not_calculated", "reason": f"maintenance flow is {q_maint.missing.value}"}
    qm = q_maint.number
    if qm <= 0:
        return {"status": "not_applicable", "reason": "no maintenance flaring in the case"}
    q_cap_r, _, _ = captured_delivered(p)
    limits = {
        "maintenance_capturable": p["capture_efficiency"] * qm,
        "spare_recovery_capacity": max(0.0, p["fgr_capacity"] - q_cap_r),
        "spare_destination_headroom": max(0.0, p["demand"] / p["conditioning_efficiency"] - q_cap_r),
    }
    ctl = min(limits, key=limits.get)
    q_cap = limits[ctl]
    q_del = p["conditioning_efficiency"] * q_cap
    v_del = q_del * DAYS_PER_YEAR * p["availability"]
    gross = v_del * p["lhv_recovered"] * p["fuel_value"] / 1e6
    power = p["power_kw_per_mmscfd"] * q_cap * HOURS_PER_YEAR * p["availability"] / 1000.0 * p["power_cost"] / 1e6
    net = gross - power
    life = int(round(p["life_years"]))
    return {
        "status": "scenario",
        "evidence": "scenario",
        "q_maintenance_mmscfd": qm,
        "q_captured_mmscfd": q_cap,
        "q_delivered_mmscfd": q_del,
        "controlling_constraint": ctl,
        "limits_mmscfd": limits,
        "incremental_net_musd_per_year": net,
        "incremental_npv_musd": npv(p["discount_rate"], [0.0] + [net] * life),
        "caveat": CAVEAT,
    }
