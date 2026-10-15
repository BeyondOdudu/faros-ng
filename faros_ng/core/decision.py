"""evaluate_case(): the governing chain, deterministic and Streamlit-free.

public intelligence -> evidence confidence -> safety and verification gate ->
flare-duty classification -> eligible flow -> route feasibility ->
scenario economics -> recommendation OR justified refusal.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from typing import Any

from .case import CaseInput, RouteId, Tri
from .economics import EconLabel, evaluate_economics
from .emissions import emissions_ledger
from .evidence import combine
from .flow import flow_balance
from .gates import classify_duty, safety_gate, verification_gate
from .maintenance import maintenance_scenario
from .optimization import allocate
from .routes import ENABLERS, Reason, RouteStatus, screen_routes
from .sanitize import validate_case_mode
from .voi import decision_thresholds, verification_priorities
from .schemas import ASSUMPTION_VERSION, BANNER, ENGINE_VERSION, EvidenceManifest, Quantity, make_run_id

GROUP_SAFETY = "Safety design confirmation (operator)"
GROUP_DUTY = "Flare-duty classification and routine flow basis"
GROUP_ROUTE = "Destination and route verification"
NOT_ROUTE_BLOCKERS = {
    Reason.SAFE_BYPASS_UNCONFIRMED, Reason.SAFETY_GATE_UNKNOWN, Reason.FLARE_DUTY_UNVERIFIED,
    Reason.GAS_SPECIFICATION_UNKNOWN, Reason.COMPRESSION_POWER_UNKNOWN, Reason.SPACE_WEIGHT_UNVERIFIED,
    Reason.ENABLER_WITHOUT_DESTINATION,
}


def _flat_params(case: CaseInput, route, q_routine: Quantity, enabler) -> tuple[dict | None, list[str], list]:
    rp = case.recovery
    named: dict[str, Quantity] = {
        "q_routine": q_routine,
        "capture_efficiency": rp.capture_efficiency,
        "fgr_capacity": rp.fgr_capacity_mmscfd,
        "demand": route.demand,
        "conditioning_efficiency": rp.conditioning_efficiency,
        "availability": rp.availability,
        "lhv_recovered": rp.lhv_recovered_btu_scf,
        "lhv_reference": rp.lhv_reference_btu_scf,
        "fuel_value": route.fuel_value_usd_per_mmbtu,
        "power_kw_per_mmscfd": rp.recovery_power_kw_per_mmscfd,
        "power_cost": rp.power_cost_usd_per_mwh,
        "opex": route.opex_musd_per_year,
        "capex": route.capex_musd,
        "discount_rate": case.finance.discount_rate,
    }
    if enabler is not None:
        named["enabler_capex"] = enabler.capex_musd
        named["enabler_opex"] = enabler.opex_musd_per_year
    missing = [f"{k}: {q.missing.value}" for k, q in named.items() if not q.is_present]
    evid = [q.evidence for q in named.values()]
    if missing:
        return None, missing, evid
    p = {k: q.number for k, q in named.items()}
    p["capex"] += p.pop("enabler_capex", 0.0)
    p["opex"] += p.pop("enabler_opex", 0.0)
    p["life_years"] = float(case.finance.project_life_years)
    return p, [], evid


FRACTION_PARAMS = {"capture_efficiency", "conditioning_efficiency", "availability"}


def _ranges(case: CaseInput, p: dict) -> dict[str, tuple[float, float]]:
    """Stress multipliers -> absolute (adverse, favourable) values on this route's own base."""
    out = {}
    for k, (m_adv, m_fav) in case.stress_low_high.items():
        if k in p:
            adv, fav = p[k] * m_adv, p[k] * m_fav
            if k in FRACTION_PARAMS:
                adv, fav = min(max(adv, 0.0), 1.0), min(max(fav, 0.0), 1.0)
            out[k] = (adv, fav)
    return out


def evaluate_case(case: CaseInput, manifest: EvidenceManifest | None = None) -> dict[str, Any]:
    validate_case_mode(case)  # synthetic values never cross into public or operator modes
    manifest = manifest or EvidenceManifest()
    run_id = make_run_id(manifest, case)
    safety = safety_gate(case)
    verif = verification_gate(case)
    duty = classify_duty(case)
    screens = screen_routes(case, safety)

    result: dict[str, Any] = {
        "run_id": run_id,
        "engine_version": ENGINE_VERSION,
        "assumption_version": ASSUMPTION_VERSION,
        "mode": case.mode.value,
        "case_id": case.case_id,
        "banner": BANNER,
        "safety": safety.model_dump(mode="json"),
        "verification": verif.model_dump(mode="json"),
        "duty": duty.model_dump(mode="json"),
        "routes": [s.model_dump(mode="json") for s in screens],
        "flow": None,
        "economics": {},
        "emissions": {},
        "optimization": None,
        "required_confirmations": [],
        "regulatory_cost_included": False,
        "carbon_credit_included": False,
    }

    # 1. Safety is non-compensatory.
    if safety.state == Tri.FAIL:
        result["decision"] = "rejected"
        result["headline"] = "Rejected at the safety gate: " + "; ".join(safety.failures)
        result["economics_label"] = EconLabel.BLOCKED.value
        return result

    # Unknown duty or no eligible routine flow: no route is ranked.
    duty_blocked = duty.has_unknown_duty or not duty.eligible_routine.is_present
    destination_exists = any(s.admitted for s in screens)  # before the duty override
    if duty_blocked:
        for s in screens:
            if s.status in (RouteStatus.SCREENING_FEASIBLE, RouteStatus.CONDITIONAL):
                s.status = RouteStatus.REQUIRES_VERIFICATION
            if s.status == RouteStatus.REQUIRES_VERIFICATION and Reason.FLARE_DUTY_UNVERIFIED not in s.reasons:
                s.reasons.append(Reason.FLARE_DUTY_UNVERIFIED)
        result["routes"] = [s.model_dump(mode="json") for s in screens]

    groups: dict[str, list[str]] = {}
    for label in safety.required_confirmations:
        groups.setdefault(GROUP_SAFETY, []).append(label)
    for label in verif.required_confirmations:
        groups.setdefault(GROUP_DUTY, []).append(label)
    if duty.has_unknown_duty:
        groups.setdefault(GROUP_DUTY, []).append(
            "Classify flare streams of unknown duty (routine / maintenance / upset / emergency)")
    if not duty.eligible_routine.is_present:
        groups.setdefault(GROUP_DUTY, []).append(
            f"Routine flare flow is {duty.eligible_routine.missing.value}: obtain a metered or reconciled basis")

    admitted = [s for s in screens if s.admitted]
    if not destination_exists:
        by_reason: dict[Reason, list[str]] = {}
        for s in screens:
            if s.status == RouteStatus.REQUIRES_VERIFICATION:
                for r in s.reasons:
                    by_reason.setdefault(r, []).append(s.label)
        for r, labels in by_reason.items():
            if r in NOT_ROUTE_BLOCKERS:
                continue  # covered by the safety / duty groups, or a condition rather than a blocker
            groups.setdefault(GROUP_ROUTE, []).append(f"{r.value}: {', '.join(labels)}")
    if not admitted and not groups:
        groups[GROUP_ROUTE] = ["No admitted destination route: " + "; ".join(
            f"{s.label} ({s.status.value})" for s in screens if not s.is_enabler)]

    result["required_confirmations"] = [{"group": k, "items": list(dict.fromkeys(v))} for k, v in groups.items()]
    if groups:
        n = len(groups)
        result["decision"] = "economics_blocked"
        result["economics_label"] = EconLabel.BLOCKED.value
        result["headline"] = (f"Economics blocked; {'this confirmation is' if n == 1 else f'these {n} confirmations are'}"
                              f" required: " + "; ".join(groups) + ".")
        return result

    # 2. Flow balance per admitted route (eligible routine flow only).
    enabler_input = next((r for r in case.routes if r.route in ENABLERS), None)
    route_inputs = {r.route: r for r in case.routes}
    per_route = {}
    alloc_inputs = []
    for s in admitted:
        r = route_inputs[s.route]
        fb = flow_balance(duty.eligible_routine, case.recovery.capture_efficiency,
                          case.recovery.fgr_capacity_mmscfd, r.demand,
                          case.recovery.conditioning_efficiency, case.recovery.availability)
        p, missing, evid = _flat_params(case, r, duty.eligible_routine, enabler_input)
        entry = {"flow": fb.model_dump(mode="json"), "conditions": s.conditions, "status": s.status.value}
        if p is None:
            entry["economics"] = {"label": "not_calculated", "missing": missing}
        else:
            ranges = _ranges(case, p)
            econ = evaluate_economics(p, ranges)
            econ["evidence"] = combine(evid).value
            entry["economics"] = econ
            entry["params"] = p
            entry["ranges"] = {k: list(v) for k, v in ranges.items()}
            entry["voi"] = decision_thresholds(p, ranges)
            entry["verification_priorities"] = verification_priorities(entry["voi"])
            entry["maintenance_scenario"] = maintenance_scenario(p, duty.maintenance)
            entry["emissions"] = emissions_ledger(p, econ["npv_musd"], econ["bridge"]["recovery_power_mwh"])
            b = econ["bridge"]
            unit_value = ((b["gross_value_musd"] - b["recovery_power_cost_musd"]) / b["q_captured_mmscfd"]
                          if b["q_captured_mmscfd"] > 0 else 0.0)
            alloc_inputs.append({"route": s.route.value, "unit_value": unit_value,
                                 "max_mmscfd": p["demand"] / p["conditioning_efficiency"]})
        per_route[s.route.value] = entry

    result["per_route"] = per_route
    first = next(iter(per_route.values()))
    result["flow"] = first["flow"]

    # 3. Optimisation only when two or more admitted routes compete for the shared captured gas.
    if len(alloc_inputs) >= 2:
        q = duty.eligible_routine.number
        q_avail = min(case.recovery.capture_efficiency.number * q, case.recovery.fgr_capacity_mmscfd.number)
        result["optimization"] = allocate(alloc_inputs, q_avail)

    labels = [e["economics"]["label"] for e in per_route.values()]
    # Overall label reports the best admitted route; each route keeps its own label.
    order = [EconLabel.POSITIVE.value, EconLabel.POSITIVE_BUT_SENSITIVE.value, EconLabel.NEGATIVE.value]
    result["economics_label"] = next((lab for lab in order if lab in labels), "not_calculated")
    result["decision"] = "screened"
    result["headline"] = {
        EconLabel.POSITIVE.value: "Screening economics positive for at least one admitted route (not an investment approval).",
        EconLabel.POSITIVE_BUT_SENSITIVE.value: "Screening economics positive but sensitive: verify the swing inputs before spending further.",
        EconLabel.NEGATIVE.value: "Screening economics negative on current inputs.",
    }.get(result["economics_label"], "Economics not calculated: inputs missing.")
    return result


__all__ = ["evaluate_case", "RouteId"]
