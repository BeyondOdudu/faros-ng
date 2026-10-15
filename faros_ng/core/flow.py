"""Flow balance for eligible routine flare gas.

    Q_cap = min(eta_c * Q_routine, C_FGR, D / eta_p)
    Q_del = eta_p * Q_cap
    Q_routine = Q_del + Q_unrecovered + Q_reject       (closes exactly)
    V_del,annual = Q_del * 365 * availability            (availability applied once)

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from pydantic import BaseModel

from .evidence import combine
from .missingness import Missing
from .schemas import Quantity

DAYS_PER_YEAR = 365.0
BALANCE_TOL = 1e-9


class FlowResult(BaseModel):
    q_routine: Quantity
    q_capturable_by_efficiency: Quantity
    q_captured: Quantity
    q_delivered: Quantity
    q_unrecovered: Quantity
    q_conditioning_reject: Quantity
    annual_delivered_mmscf: Quantity
    controlling_constraint: str  # capture_efficiency | fgr_capacity | destination_demand | not_calculated
    balance_residual: float | None


def _nc(unit: str, inputs: list[Quantity], why: str) -> Quantity:
    return Quantity.absent(unit, Missing.NOT_CALCULATED, combine(q.evidence for q in inputs), note=why)


def flow_balance(q_routine: Quantity, eta_c: Quantity, c_fgr: Quantity, demand: Quantity,
                 eta_p: Quantity, availability: Quantity) -> FlowResult:
    inputs = [q_routine, eta_c, c_fgr, demand, eta_p, availability]
    missing = [q for q in inputs if not q.is_present]
    if missing:
        why = "missing input: " + ", ".join(sorted({(q.note or q.missing.value) for q in missing}))
        nc = lambda u: _nc(u, inputs, why)  # noqa: E731
        return FlowResult(q_routine=q_routine, q_capturable_by_efficiency=nc("MMscfd"), q_captured=nc("MMscfd"),
                          q_delivered=nc("MMscfd"), q_unrecovered=nc("MMscfd"),
                          q_conditioning_reject=nc("MMscfd"), annual_delivered_mmscf=nc("MMscf/yr"),
                          controlling_constraint="not_calculated", balance_residual=None)

    qr, ec, cap, d, ep, av = (q.number for q in inputs)
    for name, v in (("capture_efficiency", ec), ("conditioning_efficiency", ep), ("availability", av)):
        if not 0.0 <= v <= 1.0:
            raise ValueError(f"{name} must be a fraction in [0, 1], got {v}")
    if ep == 0.0:
        raise ValueError("conditioning_efficiency of 0 delivers nothing; treat route as rejected instead")

    candidates = {
        "capture_efficiency": ec * qr,
        "fgr_capacity": cap,
        "destination_demand": d / ep,
    }
    controlling = min(candidates, key=candidates.get)
    q_cap = candidates[controlling]
    q_del = ep * q_cap
    reject = q_cap - q_del
    unrec = qr - q_cap
    residual = qr - (q_del + unrec + reject)
    if abs(residual) > BALANCE_TOL * max(1.0, qr):
        raise AssertionError(f"flow balance does not close: residual {residual}")

    ev = combine(q.evidence for q in inputs)
    mk = lambda v, u="MMscfd": Quantity(value=v, unit=u, evidence=ev)  # noqa: E731
    return FlowResult(
        q_routine=q_routine,
        q_capturable_by_efficiency=mk(ec * qr),
        q_captured=mk(q_cap),
        q_delivered=mk(q_del),
        q_unrecovered=mk(unrec),
        q_conditioning_reject=mk(reject),
        annual_delivered_mmscf=mk(q_del * DAYS_PER_YEAR * av, "MMscf/yr"),
        controlling_constraint=controlling,
        balance_residual=residual,
    )


def scale_quantity(q: Quantity, factor: float) -> Quantity:
    if not q.is_present:
        return q
    return q.model_copy(update={"value": q.number * factor})
