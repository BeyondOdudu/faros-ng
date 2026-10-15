"""Demonstration cases. D-01 is a SYNTHETIC deepwater FPSO; it is not any real facility.

D-01 exists in two modes:
  * SYNTHETIC_DEMONSTRATION: every operator-only input is a fabricated value, so
    the full chain runs through to screening economics.
  * PUBLIC_SCREENING: only what public intelligence can support; operator-only
    inputs are unknown, so the engine returns a justified refusal.
D-02 and D-03 are deliberate failure cases (safety fail; unknown flare duty).

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from .core.case import (AssetContext, CaseInput, FinanceParameters, FlareDuty, FlareStream, GateInput,
                        RecoveryParameters, RouteId, RouteInput, SafetyGates, Tri, VerificationGates)
from .core.evidence import EvidenceClass as E
from .core.evidence import OperatingMode
from .core.missingness import Missing
from .core.schemas import Quantity
from .countries.ng import prices

SYN = E.SYNTHETIC


def q(v: float, unit: str, ev: E = SYN, note: str | None = None) -> Quantity:
    return Quantity(value=v, unit=unit, evidence=ev, note=note)


def unk(unit: str, why: Missing = Missing.WITHHELD, note: str | None = None) -> Quantity:
    return Quantity.absent(unit, why, E.ASSUMED, note=note)


def g(state: Tri, ev: E = SYN, note: str | None = None) -> GateInput:
    return GateInput(state=state, evidence=ev, note=note)


STRESS = {
    # parameter: (adverse multiplier, favourable multiplier) on each route's own base value
    "q_routine": (0.70, 1.25),
    "fuel_value": (0.625, 1.50),
    "capex": (1.50, 0.75),
    "availability": (0.92, 1.04),
    "opex": (1.50, 0.80),
    "capture_efficiency": (0.89, 1.05),
    "discount_rate": (1.20, 0.80),
}

NA_VALUE = Quantity.absent("USD/MMBtu", Missing.NOT_APPLICABLE, E.ASSUMED, note="enabler has no benefit of its own")


def d01_synthetic() -> CaseInput:
    return CaseInput(
        case_id="D-01",
        title="D-01 synthetic deepwater FPSO",
        mode=OperatingMode.SYNTHETIC_DEMONSTRATION,
        asset_context=AssetContext.DEEPWATER_FPSO,
        description="Fabricated spread-moored FPSO in ~1,000 m water. Not any real facility.",
        streams=[
            FlareStream(name="LP separator off-gas (HP/LP flare header, continuous)", duty=FlareDuty.ROUTINE,
                        flow=q(4.0, "MMscfd"), duty_evidence=SYN),
            FlareStream(name="Compressor maintenance blowdowns", duty=FlareDuty.MAINTENANCE,
                        flow=q(0.5, "MMscfd"), duty_evidence=SYN),
            FlareStream(name="Purge and pilot", duty=FlareDuty.PILOT, flow=q(0.15, "MMscfd"), duty_evidence=SYN),
            FlareStream(name="Process upset relief (annualised)", duty=FlareDuty.PROCESS_UPSET,
                        flow=q(0.35, "MMscfd"), duty_evidence=SYN),
        ],
        safety=SafetyGates(
            safe_bypass_to_flare_retained=g(Tri.PASS),
            emergency_relief_capacity_unaffected=g(Tri.PASS),
            purge_and_pilot_retained=g(Tri.PASS),
            oxygen_ingress_controlled=g(Tri.PASS),
        ),
        verification=VerificationGates(
            flare_duty_classification_verified=g(Tri.PASS),
            routine_flow_basis_verified=g(Tri.PASS),
        ),
        recovery=RecoveryParameters(
            capture_efficiency=q(0.90, "fraction", E.ASSUMED),
            fgr_capacity_mmscfd=q(3.0, "MMscfd"),
            conditioning_efficiency=q(0.95, "fraction", E.ASSUMED),
            availability=q(0.92, "fraction", E.ASSUMED),
            lhv_recovered_btu_scf=q(1150.0, "Btu/scf"),
            lhv_reference_btu_scf=q(1000.0, "Btu/scf", E.ASSUMED),
            recovery_power_kw_per_mmscfd=q(180.0, "kW per MMscfd", E.ASSUMED),
            power_cost_usd_per_mwh=q(60.0, "USD/MWh", E.ASSUMED),
        ),
        finance=FinanceParameters(discount_rate=q(0.10, "fraction", E.ASSUMED), project_life_years=10),
        routes=[
            RouteInput(route=RouteId.LP_FLARE_GAS_RECOVERY,
                       destination_available=g(Tri.PASS), gas_specification_known=g(Tri.PASS),
                       compression_power_sufficient=g(Tri.PASS), space_weight_verified=g(Tri.UNKNOWN),
                       demand=q(3.0, "MMscfd"), capex_musd=q(8.0, "MUSD"), opex_musd_per_year=q(0.5, "MUSD/yr"),
                       benefit_basis="enabler: no benefit of its own", fuel_value_usd_per_mmbtu=NA_VALUE),
            RouteInput(route=RouteId.FUEL_GAS_SUBSTITUTION,
                       destination_available=g(Tri.PASS), gas_specification_known=g(Tri.PASS),
                       compression_power_sufficient=g(Tri.PASS), space_weight_verified=g(Tri.PASS),
                       demand=q(2.5, "MMscfd"), capex_musd=q(4.0, "MUSD"), opex_musd_per_year=q(0.4, "MUSD/yr"),
                       benefit_basis="released process gas valued at export netback (energy basis)",
                       fuel_value_usd_per_mmbtu=q(prices.value("export_netback_fuel_substitution"), "USD/MMBtu", E.SCENARIO)),
            RouteInput(route=RouteId.EXPORT_TIE_IN,
                       destination_available=g(Tri.PASS), gas_specification_known=g(Tri.UNKNOWN),
                       compression_power_sufficient=g(Tri.PASS), space_weight_verified=g(Tri.PASS),
                       demand=q(1.5, "MMscfd"), capex_musd=q(9.0, "MUSD"), opex_musd_per_year=q(0.6, "MUSD/yr"),
                       benefit_basis="export sales gas netback (energy basis)",
                       fuel_value_usd_per_mmbtu=q(prices.value("export_netback_tie_in"), "USD/MMBtu", E.SCENARIO)),
            RouteInput(route=RouteId.GAS_REINJECTION,
                       destination_available=g(Tri.PASS), gas_specification_known=g(Tri.PASS),
                       compression_power_sufficient=g(Tri.UNKNOWN), space_weight_verified=g(Tri.PASS),
                       reservoir_acceptance=g(Tri.UNKNOWN),
                       demand=q(4.0, "MMscfd"), capex_musd=q(15.0, "MUSD"), opex_musd_per_year=q(0.9, "MUSD/yr"),
                       benefit_basis="no direct sales value; deferred-resource value not credited",
                       fuel_value_usd_per_mmbtu=q(0.0, "USD/MMBtu", E.SCENARIO)),
        ],
        stress_low_high=STRESS,
    )


def d01_public() -> CaseInput:
    """Same asset class, public evidence only: operator-only inputs are unknown or withheld."""
    c = d01_synthetic()
    U = Tri.UNKNOWN
    pub = c.model_copy(deep=True, update={
        "mode": OperatingMode.PUBLIC_SCREENING,
        "title": "D-01 deepwater FPSO class: public screening view",
        "description": ("Public intelligence can show an offshore flare signal of this order, but not its "
                        "duty, header conditions, composition or safety design. Synthetic values removed."),
        "streams": [FlareStream(name="Satellite-detected offshore flare signal (duty unknown)",
                                duty=FlareDuty.UNKNOWN,
                                flow=unk("MMscfd", Missing.NOT_AVAILABLE,
                                         note="annual satellite volume is not a routine-flow basis"),
                                duty_evidence=E.ASSUMED)],
        "safety": SafetyGates(**{k: GateInput(state=U, evidence=E.ASSUMED, note="operator confirmation required")
                                 for k in SafetyGates.model_fields}),
        "verification": VerificationGates(**{k: GateInput(state=U, evidence=E.ASSUMED)
                                             for k in VerificationGates.model_fields}),
    })
    rp = pub.recovery.model_copy(update={
        "fgr_capacity_mmscfd": unk("MMscfd"),
        "lhv_recovered_btu_scf": unk("Btu/scf"),
    })
    routes = []
    for r in pub.routes:
        routes.append(r.model_copy(update={
            "destination_available": GateInput(state=U, evidence=E.ASSUMED),
            "gas_specification_known": GateInput(state=U, evidence=E.ASSUMED),
            "compression_power_sufficient": GateInput(state=U, evidence=E.ASSUMED),
            "space_weight_verified": GateInput(state=U, evidence=E.ASSUMED),
            "reservoir_acceptance": GateInput(state=U, evidence=E.ASSUMED) if r.reservoir_acceptance else None,
            "demand": unk("MMscfd"), "capex_musd": unk("MUSD"), "opex_musd_per_year": unk("MUSD/yr"),
        }))
    return pub.model_copy(update={"recovery": rp, "routes": routes})


def d02_safety_fail() -> CaseInput:
    c = d01_synthetic()
    safety = c.safety.model_copy(update={
        "safe_bypass_to_flare_retained": g(Tri.FAIL, note="synthetic: recovery skid would block flare header")})
    return c.model_copy(update={"case_id": "D-02", "title": "D-02 synthetic: safety gate fails", "safety": safety})


def d03_unknown_duty() -> CaseInput:
    c = d01_synthetic()
    streams = [s.model_copy(update={"duty": FlareDuty.UNKNOWN}) if s.duty == FlareDuty.ROUTINE else s
               for s in c.streams]
    verif = c.verification.model_copy(update={"flare_duty_classification_verified": g(Tri.UNKNOWN)})
    return c.model_copy(update={"case_id": "D-03", "title": "D-03 synthetic: flare duty unknown",
                                "streams": streams, "verification": verif})


def o01_onshore_synthetic() -> CaseInput:
    """SYNTHETIC onshore flow station: exercises the onshore routes and the asset-context gate."""
    P, U, F = Tri.PASS, Tri.UNKNOWN, Tri.FAIL

    def route(rid, dest, spec, power, space, demand, capex, opex, basis, value, ev=E.SCENARIO):
        return RouteInput(route=rid, destination_available=g(dest), gas_specification_known=g(spec),
                          compression_power_sufficient=g(power), space_weight_verified=g(space),
                          demand=q(demand, "MMscfd"), capex_musd=q(capex, "MUSD"),
                          opex_musd_per_year=q(opex, "MUSD/yr"), benefit_basis=basis,
                          fuel_value_usd_per_mmbtu=value if isinstance(value, Quantity) else q(value, "USD/MMBtu", ev))

    return CaseInput(
        case_id="O-01",
        title="O-01 synthetic onshore flow station",
        mode=OperatingMode.SYNTHETIC_DEMONSTRATION,
        asset_context=AssetContext.ONSHORE,
        description="Fabricated onshore associated-gas flow station. Not any real facility.",
        streams=[
            FlareStream(name="Associated gas from separators (continuous)", duty=FlareDuty.ROUTINE,
                        flow=q(6.0, "MMscfd")),
            FlareStream(name="Planned maintenance flaring", duty=FlareDuty.MAINTENANCE, flow=q(0.4, "MMscfd")),
            FlareStream(name="Pilot", duty=FlareDuty.PILOT, flow=q(0.1, "MMscfd")),
            FlareStream(name="Emergency relief (annualised)", duty=FlareDuty.EMERGENCY, flow=q(0.3, "MMscfd")),
        ],
        safety=SafetyGates(safe_bypass_to_flare_retained=g(P), emergency_relief_capacity_unaffected=g(P),
                           purge_and_pilot_retained=g(P), oxygen_ingress_controlled=g(P)),
        verification=VerificationGates(flare_duty_classification_verified=g(P), routine_flow_basis_verified=g(P)),
        recovery=RecoveryParameters(
            capture_efficiency=q(0.92, "fraction", E.ASSUMED),
            fgr_capacity_mmscfd=q(3.8, "MMscfd"),
            conditioning_efficiency=q(0.93, "fraction", E.ASSUMED),
            availability=q(0.90, "fraction", E.ASSUMED),
            lhv_recovered_btu_scf=q(1250.0, "Btu/scf"),
            lhv_reference_btu_scf=q(1000.0, "Btu/scf", E.ASSUMED),
            recovery_power_kw_per_mmscfd=q(160.0, "kW per MMscfd", E.ASSUMED),
            power_cost_usd_per_mwh=q(70.0, "USD/MWh", E.ASSUMED),
        ),
        finance=FinanceParameters(discount_rate=q(0.10, "fraction", E.ASSUMED), project_life_years=10),
        routes=[
            route(RouteId.LP_FLARE_GAS_RECOVERY, P, P, P, P, 3.8, 10.0, 0.6, "enabler: no benefit of its own",
                  NA_VALUE),
            route(RouteId.GAS_TO_POWER, P, P, P, P, 3.0, 4.0, 0.5,
                  "gas sold to an existing power plant at the regulated domestic base price (energy basis)",
                  q(prices.GAS_TO_POWER, "USD/MMBtu", E.RETRIEVED,
                    note="NMDPRA 2026 Domestic Base Price, effective 2026-04-01")),
            route(RouteId.CNG, P, U, P, P, 1.0, 8.0, 1.0, "CNG displacing diesel for industrial users (energy basis)",
                  prices.value("cng_diesel_displacement")),
            route(RouteId.PIPELINE, U, P, P, P, 4.0, 12.0, 0.4, "sales gas into a trunk line (energy basis)",
                  prices.value("pipeline_sales")),
            route(RouteId.MINI_LNG, F, P, P, P, 2.0, 40.0, 2.5, "small-scale LNG to off-grid buyers",
                  prices.value("mini_lng")),
            route(RouteId.LPG_NGL, P, P, F, P, 1.5, 15.0, 1.2, "LPG/NGL liquids value (energy basis)",
                  prices.value("lpg_ngl_liquids")),
            route(RouteId.EXPORT_TIE_IN, P, P, P, P, 2.0, 9.0, 0.6, "deepwater export route",
                  prices.value("export_netback_tie_in")),
        ],
        stress_low_high=STRESS,
    )


def operator_template() -> CaseInput:
    """Blank SANITIZED_OPERATOR_REVIEW case: every operator input absent, every gate unknown."""
    NA = Missing.NOT_AVAILABLE

    def blank(unit):
        return unk(unit, NA, note="operator to supply: set value, set missing to null, choose evidence class")

    def r(rid, reservoir=False):
        return RouteInput(route=rid, reservoir_acceptance=GateInput() if reservoir else None,
                          demand=blank("MMscfd"), capex_musd=blank("MUSD"), opex_musd_per_year=blank("MUSD/yr"),
                          benefit_basis="operator to state the single valuation basis",
                          fuel_value_usd_per_mmbtu=blank("USD/MMBtu"))

    return CaseInput(
        case_id="OP-XX",
        title="Sanitized operator case (template)",
        mode=OperatingMode.SANITIZED_OPERATOR_REVIEW,
        asset_context=AssetContext.DEEPWATER_FPSO,
        description="De-identified. Do not include names, coordinates, licence numbers or header conditions.",
        streams=[FlareStream(name=f"Stream {i + 1}", duty=d, flow=blank("MMscfd"))
                 for i, d in enumerate([FlareDuty.ROUTINE, FlareDuty.MAINTENANCE, FlareDuty.PILOT,
                                        FlareDuty.PROCESS_UPSET])],
        safety=SafetyGates(),
        verification=VerificationGates(),
        recovery=RecoveryParameters(
            capture_efficiency=blank("fraction"), fgr_capacity_mmscfd=blank("MMscfd"),
            conditioning_efficiency=blank("fraction"), availability=blank("fraction"),
            lhv_recovered_btu_scf=blank("Btu/scf"), lhv_reference_btu_scf=q(1000.0, "Btu/scf", E.ASSUMED),
            recovery_power_kw_per_mmscfd=blank("kW per MMscfd"), power_cost_usd_per_mwh=blank("USD/MWh")),
        finance=FinanceParameters(discount_rate=q(0.10, "fraction", E.ASSUMED), project_life_years=10),
        routes=[r(RouteId.LP_FLARE_GAS_RECOVERY), r(RouteId.FUEL_GAS_SUBSTITUTION), r(RouteId.EXPORT_TIE_IN),
                r(RouteId.GAS_REINJECTION, reservoir=True)],
        stress_low_high=STRESS,
    )


def synthetic_reconciliation():
    """SYNTHETIC reporting units and SYNTHETIC satellite values (never real public sites), so fabricated operator
    reports are never paired with a real operator's flares. Returns (reported, satellite_obs)."""
    import pandas as pd

    sat = {  # site: {year: million m3 or None (not detected)}
        "syn:s_01": {2024: 70.0, 2025: 64.0}, "syn:s_02": {2024: 50.0, 2025: 46.0},
        "syn:s_03": {2024: 80.0, 2025: 85.0},
        "syn:s_04": {2024: 30.0, 2025: 28.0},
        "syn:s_05": {2024: None, 2025: None},
        "syn:s_06": {2024: 22.0, 2025: 25.0},
    }
    obs = pd.DataFrame([{"flare_site_id": s, "year": y, "value": v,
                         "missing": None if v is not None else "not_detected_during_valid_observation",
                         "evidence": "synthetic"} for s, ys in sat.items() for y, v in ys.items()])
    rep = [("SYN-U1", "syn:s_01;syn:s_02", {2024: 115.0, 2025: 104.0}),
           ("SYN-U2", "syn:s_03", {2024: 40.0, 2025: 45.0}),
           ("SYN-U3", "syn:s_04", {2024: 50.0, 2025: 47.0}),
           ("SYN-U4", "syn:s_05", {2024: 3.0, 2025: 2.6}),
           ("SYN-U5", "syn:s_06", {2024: None, 2025: None})]
    reported = pd.DataFrame([{"unit_id": u, "year": y, "reported_flare_volume_mm3": v, "evidence": "synthetic",
                              "linked_flare_site_ids": links} for u, links, ys in rep for y, v in ys.items()])
    return reported, obs


ALL_CASES = {
    "D-01 (synthetic)": d01_synthetic,
    "D-01 (public view)": d01_public,
    "D-02 (safety fail)": d02_safety_fail,
    "D-03 (unknown duty)": d03_unknown_duty,
    "O-01 (onshore synthetic)": o01_onshore_synthetic,
}
