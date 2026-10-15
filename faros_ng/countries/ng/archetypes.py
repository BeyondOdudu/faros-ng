"""Generic recovery-route archetypes for public-mode verification priority (Nigeria pack).

Every value is an engineering default (evidence class `assumed`, register IDs G-xx), except gas values,
which come from prices.py (gas-to-power uses the dated NMDPRA domestic base price). These are not any
facility's data and are used only to locate break-even routine flow: they never produce economics for a
public flare site.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from .prices import value as price

COMMON = {
    "capture_efficiency": 0.90,
    "conditioning_efficiency": 0.95,
    "availability": 0.92,
    "lhv_recovered": 1150.0,
    "lhv_reference": 1000.0,
    "power_kw_per_mmscfd": 180.0,
    "power_cost": 60.0,
    "discount_rate": 0.10,
    "life_years": 10.0,
}

# id: (context, label, package-specific parameters)
ARCHETYPES = {
    "DW-FGS": ("deepwater", "LP flare-gas recovery + onboard fuel-gas substitution",
               {"fgr_capacity": 3.0, "demand": 2.5, "capex": 12.0, "opex": 0.9,
                "fuel_value": price("export_netback_fuel_substitution")}),
    "SW-TIE": ("shallow_water", "LP flare-gas recovery + tie-in to existing gas gathering",
               {"fgr_capacity": 5.0, "demand": 4.5, "capex": 20.0, "opex": 1.5,
                "fuel_value": price("shallow_water_gathering")}),
    "ON-G2P": ("onshore", "LP flare-gas recovery + gas-to-power",
               {"fgr_capacity": 3.8, "demand": 3.0, "capex": 14.0, "opex": 1.1,
                "fuel_value": price("ng_domestic_base_price_power")}),
    "ON-CNG-S": ("onshore", "Small skid-mounted CNG (diesel displacement)",
                 {"fgr_capacity": 0.6, "demand": 0.5, "capex": 3.5, "opex": 0.35,
                  "fuel_value": price("cng_diesel_displacement")}),
}
EVIDENCE = "assumed"
REGISTER_IDS = {"DW-FGS": "G-01", "SW-TIE": "G-02", "ON-G2P": "G-03", "ON-CNG-S": "G-04"}


def params(archetype_id: str) -> dict:
    _, _, specific = ARCHETYPES[archetype_id]
    return {**COMMON, **specific, "q_routine": specific["fgr_capacity"] * 2}
