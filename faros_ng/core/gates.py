"""Tri-state, non-compensatory gates and the flare-duty gate.

No weighted score ever mixes safety, NPV and emissions: one failed safety gate
rejects the case whatever the economics would have shown.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from pydantic import BaseModel

from .case import CaseInput, FlareDuty, GateInput, Tri
from .evidence import EvidenceClass, combine, weakest
from .missingness import Missing
from .schemas import Quantity

SAFETY_LABELS = {
    "safe_bypass_to_flare_retained": "Safe bypass to flare retained when recovery trips",
    "emergency_relief_capacity_unaffected": "Emergency relief capacity unaffected",
    "purge_and_pilot_retained": "Flare purge and pilot retained",
    "oxygen_ingress_controlled": "Oxygen ingress into recovered gas controlled",
}
VERIFICATION_LABELS = {
    "flare_duty_classification_verified": "Flare-duty classification verified (routine vs non-routine)",
    "routine_flow_basis_verified": "Routine flare flow basis verified (metered or reconciled)",
}

ELIGIBLE = {FlareDuty.ROUTINE}
SEPARATE_SCENARIO = {FlareDuty.MAINTENANCE}
SAFETY_LOCKED = {FlareDuty.PROCESS_UPSET, FlareDuty.EMERGENCY, FlareDuty.PURGE, FlareDuty.PILOT}


class GateOutcome(BaseModel):
    key: str
    label: str
    state: Tri
    evidence: EvidenceClass
    note: str | None = None


class GateSummary(BaseModel):
    state: Tri  # overall: FAIL if any fail, else UNKNOWN if any unknown, else PASS
    gates: list[GateOutcome]

    @property
    def required_confirmations(self) -> list[str]:
        return [g.label for g in self.gates if g.state == Tri.UNKNOWN]

    @property
    def failures(self) -> list[str]:
        return [g.label for g in self.gates if g.state == Tri.FAIL]


def _summarise(items: dict[str, GateInput], labels: dict[str, str]) -> GateSummary:
    outs = [GateOutcome(key=k, label=labels[k], state=g.state, evidence=g.evidence, note=g.note)
            for k, g in items.items()]
    states = {o.state for o in outs}
    overall = Tri.FAIL if Tri.FAIL in states else Tri.UNKNOWN if Tri.UNKNOWN in states else Tri.PASS
    return GateSummary(state=overall, gates=outs)


def safety_gate(case: CaseInput) -> GateSummary:
    return _summarise({k: getattr(case.safety, k) for k in SAFETY_LABELS}, SAFETY_LABELS)


def verification_gate(case: CaseInput) -> GateSummary:
    return _summarise({k: getattr(case.verification, k) for k in VERIFICATION_LABELS}, VERIFICATION_LABELS)


class DutyClassification(BaseModel):
    eligible_routine: Quantity  # only this reaches the economic engine
    maintenance: Quantity  # separate scenario, never blended into routine
    excluded_safety_locked: Quantity
    unknown_duty: Quantity
    has_unknown_duty: bool
    rows: list[dict]


def _sum(qs: list[Quantity], unit: str = "MMscfd") -> Quantity:
    if not qs:
        return Quantity(value=0.0, unit=unit, evidence=EvidenceClass.DERIVED, missing=Missing.ZERO,
                        note="no stream of this duty in the case")
    if any(not q.is_present for q in qs):
        bad = next(q for q in qs if not q.is_present)
        return Quantity.absent(unit, Missing.NOT_CALCULATED, combine(q.evidence for q in qs),
                               note=f"a contributing stream is {bad.missing.value}")
    return Quantity(value=sum(q.number for q in qs), unit=unit, evidence=combine(q.evidence for q in qs))


def classify_duty(case: CaseInput) -> DutyClassification:
    groups: dict[str, list[Quantity]] = {"routine": [], "maintenance": [], "locked": [], "unknown": []}
    rows = []
    for s in case.streams:
        if s.duty in ELIGIBLE:
            bucket, treatment = "routine", "eligible for recovery screening"
        elif s.duty in SEPARATE_SCENARIO:
            bucket, treatment = "maintenance", "separate maintenance scenario"
        elif s.duty in SAFETY_LOCKED:
            bucket, treatment = "locked", "excluded: safety-locked"
        else:
            bucket, treatment = "unknown", "requires verification: no route ranked"
        # Duty evidence caps the flow evidence (a verified flow of an assumed duty is still assumed).
        q = s.flow
        if q.is_present:
            q = q.model_copy(update={"evidence": weakest([q.evidence, s.duty_evidence])})
        groups[bucket].append(q)
        rows.append({"stream": s.name, "duty": s.duty.value, "treatment": treatment,
                     "flow": q.value, "missing": q.missing.value if q.missing else None,
                     "evidence": q.evidence.value})
    return DutyClassification(
        eligible_routine=_sum(groups["routine"]),
        maintenance=_sum(groups["maintenance"]),
        excluded_safety_locked=_sum(groups["locked"]),
        unknown_duty=_sum(groups["unknown"]),
        has_unknown_duty=bool(groups["unknown"]),
        rows=rows,
    )
