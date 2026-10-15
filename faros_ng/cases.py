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

SYN = E.SYNTHETIC


def q(v: float, unit: str, ev: E = SYN, note: str | None = None) -> Quantity:
    return Quantity(value=v, unit=unit, evidence=ev, note=note)


def unk(unit: str, why: Missing = Missing.WITHHELD, note: str | None = None) -> Quantity:
    return Quantity.absent(unit, why, E.ASSUMED, note=note)


def g(state: Tri, ev: E = SYN, note: str | None = None) -> GateInput:
    return GateInput(state=state, evidence=ev, note=note)


STRESS = {
    # parameter: (adverse value, favourable value)
    "q_routine": (2.8, 5.0),
    "fuel_value": (2.5, 6.0),
    "capex": (18.0, 9.0),
    "availability": (0.85, 0.96),
    "opex": (1.4, 0.7),
    "capture_efficiency": (0.80, 0.95),
    "discount_rate": (0.12, 0.08),
}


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
                       benefit_basis="enabler: no benefit of its own", fuel_value_usd_per_mmbtu=q(0.0, "USD/MMBtu")),
            RouteInput(route=RouteId.FUEL_GAS_SUBSTITUTION,
                       destination_available=g(Tri.PASS), gas_specification_known=g(Tri.PASS),
                       compression_power_sufficient=g(Tri.PASS), space_weight_verified=g(Tri.PASS),
                       demand=q(2.5, "MMscfd"), capex_musd=q(4.0, "MUSD"), opex_musd_per_year=q(0.4, "MUSD/yr"),
                       benefit_basis="released process gas valued at export netback (energy basis)",
                       fuel_value_usd_per_mmbtu=q(4.0, "USD/MMBtu", E.SCENARIO)),
            RouteInput(route=RouteId.EXPORT_TIE_IN,
                       destination_available=g(Tri.PASS), gas_specification_known=g(Tri.UNKNOWN),
                       compression_power_sufficient=g(Tri.PASS), space_weight_verified=g(Tri.PASS),
                       demand=q(1.5, "MMscfd"), capex_musd=q(9.0, "MUSD"), opex_musd_per_year=q(0.6, "MUSD/yr"),
                       benefit_basis="export sales gas netback (energy basis)",
                       fuel_value_usd_per_mmbtu=q(3.2, "USD/MMBtu", E.SCENARIO)),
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


ALL_CASES = {
    "D-01 (synthetic)": d01_synthetic,
    "D-01 (public view)": d01_public,
    "D-02 (safety fail)": d02_safety_fail,
    "D-03 (unknown duty)": d03_unknown_duty,
}
