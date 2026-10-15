"""Engine tests: equations, gates, balances, missingness, mode and double-count guards.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import math

import pytest

from faros_ng.cases import d01_public, d01_synthetic, d02_safety_fail, d03_unknown_duty
from faros_ng.core import economics as ec
from faros_ng.core.case import FlareDuty, Tri
from faros_ng.core.decision import evaluate_case
from faros_ng.core.emissions import emissions_ledger
from faros_ng.core.evidence import EvidenceClass as E
from faros_ng.core.evidence import ModeViolation, OperatingMode, check_mode_write, combine, weakest
from faros_ng.core.flow import flow_balance
from faros_ng.core.missingness import Missing, display
from faros_ng.core.optimization import allocate
from faros_ng.core.schemas import Quantity, make_run_id


def q(v, u="MMscfd", ev=E.SYNTHETIC):
    return Quantity(value=v, unit=u, evidence=ev)


# --- missingness ---------------------------------------------------------

def test_missing_is_never_zero():
    m = Quantity.absent("MMscfd", Missing.NOT_OBSERVED)
    with pytest.raises(ValueError):
        _ = m.number
    assert display(None, Missing.NOT_OBSERVED) == "not observed"
    assert display(0.0, Missing.ZERO) == "0.00"


def test_value_none_requires_reason():
    with pytest.raises(ValueError):
        Quantity(value=None, unit="x", evidence=E.ASSUMED)


def test_missing_reason_cannot_carry_number():
    with pytest.raises(ValueError):
        Quantity(value=3.0, unit="x", evidence=E.ASSUMED, missing=Missing.UNKNOWN)


# --- evidence and modes ----------------------------------------------------

def test_weakest_input_rule():
    assert weakest([E.OBSERVED, E.ASSUMED, E.RETRIEVED]) == E.ASSUMED
    assert combine([E.VERIFIED, E.OBSERVED]) == E.DERIVED  # a calculation is at best derived
    assert combine([E.OBSERVED, E.SYNTHETIC]) == E.SYNTHETIC


def test_synthetic_cannot_overwrite_public():
    with pytest.raises(ModeViolation):
        check_mode_write(OperatingMode.PUBLIC_SCREENING, OperatingMode.SYNTHETIC_DEMONSTRATION, E.RETRIEVED, E.SYNTHETIC)
    with pytest.raises(ModeViolation):
        check_mode_write(OperatingMode.PUBLIC_SCREENING, OperatingMode.PUBLIC_SCREENING, E.OBSERVED, E.SYNTHETIC)


def test_run_id_deterministic_and_mode_sensitive():
    a, b = make_run_id({}, d01_synthetic()), make_run_id({}, d01_synthetic())
    assert a == b and len(a) == 64
    assert evaluate_case(d01_synthetic())["run_id"] != evaluate_case(d01_public())["run_id"]


# --- flow balance -----------------------------------------------------------

@pytest.mark.parametrize("qr,cap,d,ctl", [(4.0, 10.0, 10.0, "capture_efficiency"),
                                          (4.0, 2.0, 10.0, "fgr_capacity"),
                                          (4.0, 10.0, 1.0, "destination_demand")])
def test_flow_balance_closes_and_names_constraint(qr, cap, d, ctl):
    fb = flow_balance(q(qr), q(0.9, "fraction"), q(cap), q(d), q(0.95, "fraction"), q(0.92, "fraction"))
    assert fb.controlling_constraint == ctl
    total = fb.q_delivered.number + fb.q_unrecovered.number + fb.q_conditioning_reject.number
    assert math.isclose(total, qr, rel_tol=1e-12)
    assert math.isclose(fb.q_delivered.number, 0.95 * fb.q_captured.number)
    # availability applied exactly once
    assert math.isclose(fb.annual_delivered_mmscf.number, fb.q_delivered.number * 365 * 0.92)


def test_flow_balance_missing_input_is_not_calculated_not_zero():
    fb = flow_balance(Quantity.absent("MMscfd", Missing.UNKNOWN), q(0.9), q(3), q(2), q(0.95), q(0.92))
    assert fb.q_delivered.missing == Missing.NOT_CALCULATED
    assert fb.controlling_constraint == "not_calculated"


# --- economics --------------------------------------------------------------

BASE = dict(q_routine=4.0, capture_efficiency=0.9, fgr_capacity=3.0, demand=2.5, conditioning_efficiency=0.95,
            availability=0.92, lhv_recovered=1150.0, lhv_reference=1000.0, fuel_value=4.0,
            power_kw_per_mmscfd=180.0, power_cost=60.0, opex=0.9, capex=12.0, discount_rate=0.10, life_years=10)


def test_value_bridge_energy_basis():
    b = ec.value_bridge(BASE)
    v = 2.5 * 365 * 0.92
    assert math.isclose(b["annual_delivered_mmscf"], v)
    assert math.isclose(b["energy_mmbtu"], v * 1150.0)  # V x (LHV_rec/LHV_ref) x LHV_ref
    assert math.isclose(b["gross_value_musd"], v * 1150.0 * 4.0 / 1e6)


def test_npv_irr_payback_consistent():
    cfs = ec.cashflows(BASE)
    r = ec.irr(cfs)
    assert abs(ec.npv(r, cfs)) < 1e-4
    pb = ec.payback_years(cfs)
    assert 0 < pb < BASE["life_years"]


def test_break_even_flow_and_price_zero_npv():
    f = ec.break_even_flow(BASE)
    assert abs(ec.npv_of({**BASE, "q_routine": f})) < 1e-3
    p = ec.break_even_price(BASE)
    assert abs(ec.npv_of({**BASE, "fuel_value": p})) < 1e-3


def test_no_regulatory_or_carbon_value():
    out = ec.evaluate_economics(BASE, {})
    assert out["regulatory_cost_included"] is False and out["carbon_credit_included"] is False


def test_tornado_sorted_by_swing():
    t = ec.tornado(BASE, {"fuel_value": (2.5, 6.0), "opex": (1.4, 0.7)})
    assert t[0]["swing"] >= t[1]["swing"]


def test_emissions_net_is_baseline_minus_project():
    e = emissions_ledger(BASE, 1.0)
    assert math.isclose(e["net_co2_avoided_t_per_year"], e["baseline_tco2_per_year"] - e["project_tco2_per_year"])
    assert e["carbon_credit_eligibility"] == "not_assessed"


# --- optimisation and double counting -------------------------------------

def test_lp_never_allocates_more_than_available_and_keeps_residual():
    out = allocate([{"route": "a", "unit_value": 2, "max_mmscfd": 2.0},
                    {"route": "b", "unit_value": 1, "max_mmscfd": 2.0}], 3.0)
    total = sum(out["allocation_mmscfd"].values()) + out["residual_safe_disposal_mmscfd"]
    assert math.isclose(total, 3.0, abs_tol=1e-6)
    assert math.isclose(out["allocation_mmscfd"]["a"], 2.0, abs_tol=1e-6)


def test_lp_residual_when_routes_cannot_take_all_gas():
    out = allocate([{"route": "a", "unit_value": 1, "max_mmscfd": 1.0}], 3.0)
    assert math.isclose(out["residual_safe_disposal_mmscfd"], 2.0, abs_tol=1e-6)


# --- gates and the decision chain (deliberate failure cases) ---------------

def test_safety_fail_rejects_regardless_of_npv():
    r = evaluate_case(d02_safety_fail())
    assert r["decision"] == "rejected"
    assert r["economics"] == {} and "per_route" not in r


def test_public_mode_is_justified_refusal():
    r = evaluate_case(d01_public())
    assert r["decision"] == "economics_blocked"
    assert r["economics_label"] == "economics_blocked"
    assert "per_route" not in r  # economics hidden
    assert len(r["required_confirmations"]) == 3


def test_unknown_duty_ranks_no_route():
    r = evaluate_case(d03_unknown_duty())
    assert r["decision"] == "economics_blocked"
    assert all(s["status"] in ("requires_verification", "rejected", "not_applicable") for s in r["routes"])


def test_only_routine_reaches_economics():
    c = d01_synthetic()
    r = evaluate_case(c)
    routine = sum(s.flow.number for s in c.streams if s.duty == FlareDuty.ROUTINE)
    for e in r["per_route"].values():
        assert math.isclose(e["flow"]["q_routine"]["value"], routine)


def test_enabler_never_ranked():
    r = evaluate_case(d01_synthetic())
    assert "lp_flare_gas_recovery" not in r["per_route"]


def test_never_recommends_investment():
    for c in (d01_synthetic(), d01_public(), d02_safety_fail(), d03_unknown_duty()):
        text = str(evaluate_case(c)).lower()
        assert "recommended investment" not in text
        assert "avoided penalty" not in text


def test_enabler_without_destination():
    c = d01_synthetic()
    routes = [r.model_copy(update={"destination_available": r.destination_available.model_copy(
        update={"state": Tri.FAIL})}) for r in c.routes]
    res = evaluate_case(c.model_copy(update={"routes": routes}))
    en = next(s for s in res["routes"] if s["route"] == "lp_flare_gas_recovery")
    assert "ENABLER_WITHOUT_DESTINATION" in en["reasons"]
    assert res["decision"] == "economics_blocked"
