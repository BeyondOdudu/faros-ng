"""Nigeria country pack: gas value references.

Two kinds of number live here and are never confused:
* REFERENCES: dated, sourced public prices (evidence `retrieved`). Context and anchors only.
* SCENARIOS: values FAROS uses where no public price applies (evidence `scenario`). They are what-if inputs,
  not market quotes, and every screen labels them so.

Penalties, flare fees and carbon prices are deliberately absent: they are never a source of value in FAROS.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

AS_OF = "2026-10-15"

REFERENCES = {
    "ng_domestic_base_price_power": {
        "value": 2.18, "unit": "USD/MMBtu", "effective": "2026-04-01", "evidence": "retrieved",
        "label": "NMDPRA 2026 Domestic Base Price (gas-to-power)",
        "note": "Up from 2.13 in 2025. Summarised from secondary sources; confirm against the NMDPRA circular.",
        "source": "https://www.mondaq.com/nigeria/oil-gas-electricity/1769114/",
    },
    "ng_wholesale_commercial": {
        "value": 2.68, "unit": "USD/MMBtu", "effective": "2026-04-01", "evidence": "retrieved",
        "label": "NMDPRA 2026 wholesale price, commercial sector",
        "note": "Summarised from secondary sources; confirm against the NMDPRA circular.",
        "source": "https://www.mondaq.com/nigeria/oil-gas-electricity/1769114/",
    },
    "ng_gas_based_industry_band": {
        "value": (0.90, 2.18), "unit": "USD/MMBtu", "effective": "2026-04-01", "evidence": "retrieved",
        "label": "NMDPRA 2026 price band, gas-based industries (floor, ceiling)",
        "note": "Summarised from secondary sources; confirm against the NMDPRA circular.",
        "source": "https://www.mondaq.com/nigeria/oil-gas-electricity/1769114/",
    },
}

SCENARIOS = {
    "export_netback_fuel_substitution": {
        "value": 4.0, "unit": "USD/MMBtu", "evidence": "scenario",
        "basis": "Released process gas valued at an export netback (deepwater fuel-gas substitution)."},
    "export_netback_tie_in": {
        "value": 3.2, "unit": "USD/MMBtu", "evidence": "scenario",
        "basis": "Sales-gas netback through an export tie-in."},
    "shallow_water_gathering": {
        "value": 2.8, "unit": "USD/MMBtu", "evidence": "scenario",
        "basis": "Gas delivered into existing gathering; between the domestic base and commercial prices."},
    "cng_diesel_displacement": {
        "value": 7.0, "unit": "USD/MMBtu", "evidence": "scenario",
        "basis": "Value received for CNG sold at a discount to the diesel it displaces. Not a quoted price."},
    "pipeline_sales": {
        "value": 2.8, "unit": "USD/MMBtu", "evidence": "scenario", "basis": "Sales gas into a trunk line."},
    "mini_lng": {"value": 8.0, "unit": "USD/MMBtu", "evidence": "scenario", "basis": "Small-scale LNG to off-grid buyers."},
    "lpg_ngl_liquids": {"value": 9.0, "unit": "USD/MMBtu", "evidence": "scenario",
                        "basis": "Energy-equivalent liquids value."},
}

GAS_TO_POWER = REFERENCES["ng_domestic_base_price_power"]["value"]


def value(key: str) -> float:
    if key in REFERENCES:
        return REFERENCES[key]["value"]
    return SCENARIOS[key]["value"]
