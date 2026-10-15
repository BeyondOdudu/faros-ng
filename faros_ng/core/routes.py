"""Route screening with stable statuses and reason codes.

Low-pressure flare-gas recovery is an ENABLER, not a destination: it is never
ranked on its own and without an admitted destination it reports
ENABLER_WITHOUT_DESTINATION.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel

from .case import AssetContext, CaseInput, RouteId, RouteInput, Tri
from .gates import GateSummary


class RouteStatus(str, Enum):
    SCREENING_FEASIBLE = "screening_feasible"
    CONDITIONAL = "conditional"
    REQUIRES_VERIFICATION = "requires_verification"
    REJECTED = "rejected"
    NOT_APPLICABLE = "not_applicable"


class Reason(str, Enum):
    DESTINATION_UNAVAILABLE = "DESTINATION_UNAVAILABLE"
    RESERVOIR_ACCEPTANCE_UNKNOWN = "RESERVOIR_ACCEPTANCE_UNKNOWN"
    GAS_SPECIFICATION_UNKNOWN = "GAS_SPECIFICATION_UNKNOWN"
    COMPRESSION_POWER_INSUFFICIENT = "COMPRESSION_POWER_INSUFFICIENT"
    SPACE_WEIGHT_UNVERIFIED = "SPACE_WEIGHT_UNVERIFIED"
    SAFE_BYPASS_UNCONFIRMED = "SAFE_BYPASS_UNCONFIRMED"
    ENABLER_WITHOUT_DESTINATION = "ENABLER_WITHOUT_DESTINATION"
    # Supporting codes (not route-specific but needed for a justified refusal)
    ASSET_CONTEXT_MISMATCH = "ASSET_CONTEXT_MISMATCH"
    SAFETY_GATE_FAILED = "SAFETY_GATE_FAILED"
    SAFETY_GATE_UNKNOWN = "SAFETY_GATE_UNKNOWN"
    FLARE_DUTY_UNVERIFIED = "FLARE_DUTY_UNVERIFIED"
    DESTINATION_AVAILABILITY_UNKNOWN = "DESTINATION_AVAILABILITY_UNKNOWN"
    RESERVOIR_ACCEPTANCE_FAILED = "RESERVOIR_ACCEPTANCE_FAILED"
    COMPRESSION_POWER_UNKNOWN = "COMPRESSION_POWER_UNKNOWN"


DEEPWATER_ROUTES = {RouteId.FUEL_GAS_SUBSTITUTION, RouteId.EXPORT_TIE_IN, RouteId.GAS_REINJECTION}
TRANSFER_ROUTES = {RouteId.PIPELINE, RouteId.GAS_TO_POWER, RouteId.CNG, RouteId.MINI_LNG, RouteId.LPG_NGL}
ENABLERS = {RouteId.LP_FLARE_GAS_RECOVERY}

ROUTE_LABELS = {
    RouteId.FUEL_GAS_SUBSTITUTION: "Onboard fuel-gas / power substitution",
    RouteId.EXPORT_TIE_IN: "Export / pipeline tie-in",
    RouteId.GAS_REINJECTION: "Gas reinjection",
    RouteId.LP_FLARE_GAS_RECOVERY: "Low-pressure flare-gas recovery (enabler)",
    RouteId.PIPELINE: "Pipeline to gas network",
    RouteId.GAS_TO_POWER: "Gas-to-power",
    RouteId.CNG: "Compressed natural gas (CNG)",
    RouteId.MINI_LNG: "Mini-LNG",
    RouteId.LPG_NGL: "LPG / NGL recovery",
}

ADMITTED = {RouteStatus.SCREENING_FEASIBLE, RouteStatus.CONDITIONAL}


class RouteScreen(BaseModel):
    route: RouteId
    label: str
    status: RouteStatus
    reasons: list[Reason]
    conditions: list[str]
    is_enabler: bool = False

    @property
    def admitted(self) -> bool:
        return self.status in ADMITTED and not self.is_enabler


def _applicable(route: RouteId, ctx: AssetContext) -> bool:
    if route in ENABLERS:
        return True
    if ctx == AssetContext.DEEPWATER_FPSO:
        return route in DEEPWATER_ROUTES
    if ctx in (AssetContext.ONSHORE, AssetContext.SHALLOW_WATER):
        return route in TRANSFER_ROUTES or route in {RouteId.GAS_REINJECTION, RouteId.FUEL_GAS_SUBSTITUTION}
    return False  # unknown asset context: nothing is applicable until context is confirmed


def screen_route(r: RouteInput, ctx: AssetContext, safety: GateSummary) -> RouteScreen:
    reasons: list[Reason] = []
    conditions: list[str] = []
    label = ROUTE_LABELS[r.route]

    def out(status: RouteStatus) -> RouteScreen:
        return RouteScreen(route=r.route, label=label, status=status, reasons=reasons, conditions=conditions,
                           is_enabler=r.route in ENABLERS)

    if not _applicable(r.route, ctx):
        reasons.append(Reason.ASSET_CONTEXT_MISMATCH)
        return out(RouteStatus.NOT_APPLICABLE)

    bypass = next(g for g in safety.gates if g.key == "safe_bypass_to_flare_retained")
    if safety.state == Tri.FAIL:
        reasons.append(Reason.SAFETY_GATE_FAILED)
        return out(RouteStatus.REJECTED)

    # Hard rejections first (non-compensatory).
    if r.destination_available.state == Tri.FAIL and r.route not in ENABLERS:
        reasons.append(Reason.DESTINATION_UNAVAILABLE)
    if r.compression_power_sufficient.state == Tri.FAIL:
        reasons.append(Reason.COMPRESSION_POWER_INSUFFICIENT)
    if r.reservoir_acceptance is not None and r.reservoir_acceptance.state == Tri.FAIL:
        reasons.append(Reason.RESERVOIR_ACCEPTANCE_FAILED)
    if reasons:
        return out(RouteStatus.REJECTED)

    # Verification needs: nothing ranked until resolved.
    if bypass.state == Tri.UNKNOWN:
        reasons.append(Reason.SAFE_BYPASS_UNCONFIRMED)
    if safety.state == Tri.UNKNOWN and bypass.state != Tri.UNKNOWN:
        reasons.append(Reason.SAFETY_GATE_UNKNOWN)
    if r.destination_available.state == Tri.UNKNOWN and r.route not in ENABLERS:
        reasons.append(Reason.DESTINATION_AVAILABILITY_UNKNOWN)
    if r.route == RouteId.GAS_REINJECTION and (r.reservoir_acceptance is None
                                               or r.reservoir_acceptance.state == Tri.UNKNOWN):
        reasons.append(Reason.RESERVOIR_ACCEPTANCE_UNKNOWN)
    if reasons:
        return out(RouteStatus.REQUIRES_VERIFICATION)

    # Conditional: feasible at screening level, subject to named confirmations.
    if r.gas_specification_known.state == Tri.UNKNOWN:
        reasons.append(Reason.GAS_SPECIFICATION_UNKNOWN)
        conditions.append("Confirm recovered-gas composition meets destination specification")
    if r.compression_power_sufficient.state == Tri.UNKNOWN:
        reasons.append(Reason.COMPRESSION_POWER_UNKNOWN)
        conditions.append("Confirm spare power for recovery compression")
    if r.space_weight_verified.state == Tri.UNKNOWN:
        reasons.append(Reason.SPACE_WEIGHT_UNVERIFIED)
        conditions.append("Confirm deck space and weight allowance for recovery package")
    if r.gas_specification_known.state == Tri.FAIL or r.space_weight_verified.state == Tri.FAIL:
        reasons.append(Reason.GAS_SPECIFICATION_UNKNOWN if r.gas_specification_known.state == Tri.FAIL
                       else Reason.SPACE_WEIGHT_UNVERIFIED)
        return out(RouteStatus.REJECTED)
    return out(RouteStatus.CONDITIONAL if conditions else RouteStatus.SCREENING_FEASIBLE)


def screen_routes(case: CaseInput, safety: GateSummary) -> list[RouteScreen]:
    screens = [screen_route(r, case.asset_context, safety) for r in case.routes]
    # A destination can only be reached through its enabler: enabler findings flow down.
    for en in (s for s in screens if s.is_enabler):
        for s in screens:
            if not s.admitted:
                continue
            if en.status == RouteStatus.REJECTED:
                s.status = RouteStatus.REJECTED
                s.reasons += [r for r in en.reasons if r not in s.reasons]
            elif en.status == RouteStatus.REQUIRES_VERIFICATION:
                s.status = RouteStatus.REQUIRES_VERIFICATION
                s.reasons += [r for r in en.reasons if r not in s.reasons]
            elif en.status == RouteStatus.CONDITIONAL:
                s.status = RouteStatus.CONDITIONAL
                s.reasons += [r for r in en.reasons if r not in s.reasons]
                s.conditions += [f"Enabler: {c}" for c in en.conditions]
    has_destination = any(s.admitted for s in screens)
    for s in screens:
        if s.is_enabler and s.status in ADMITTED and not has_destination:
            s.status = RouteStatus.REQUIRES_VERIFICATION
            s.reasons.append(Reason.ENABLER_WITHOUT_DESTINATION)
    return screens
