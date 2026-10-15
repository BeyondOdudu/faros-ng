"""Value of information, Monte Carlo guard, operator upload sanitization, exports and the onshore case.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import json

import pytest
from pydantic import ValidationError

from faros_ng.cases import d01_public, d01_synthetic, o01_onshore_synthetic, operator_template
from faros_ng.core import economics as ec
from faros_ng.core import montecarlo
from faros_ng.core.case import CaseInput
from faros_ng.core.decision import evaluate_case
from faros_ng.core.evidence import EvidenceClass as E
from faros_ng.core.evidence import ModeViolation, OperatingMode
from faros_ng.core.export import export_json, export_markdown
from faros_ng.core.sanitize import sanitization_issues, validate_case_mode
from faros_ng.core.schemas import BANNER, Quantity
from faros_ng.core.voi import COULD_CHANGE, NO_CHANGE


def _route(res, rid):
    return res["per_route"][rid]


# --- value of information ---------------------------------------------------

def test_threshold_is_where_npv_crosses_zero():
    e = _route(evaluate_case(d01_synthetic()), "fuel_gas_substitution")
    for row in e["voi"]:
        if row["status"] == COULD_CHANGE:
            npv = ec.npv_of({**e["params"], row["parameter"]: row["decision_threshold"]})
            assert abs(npv) < 1e-3
            lo, hi = sorted((row["adverse_value"], row["favourable_value"]))
            assert lo <= row["decision_threshold"] <= hi


def test_no_threshold_means_sign_never_changes_in_range():
    e = _route(evaluate_case(d01_synthetic()), "export_tie_in")
    for row in e["voi"]:
        if row["status"] == NO_CHANGE:
            assert (row["npv_at_adverse"] > 0) == (row["npv_at_favourable"] > 0)


def test_discount_rate_is_never_a_verification_priority():
    for rid, e in evaluate_case(o01_onshore_synthetic())["per_route"].items():
        assert "discount_rate" not in e["verification_priorities"]


def test_stress_ranges_scale_with_each_route():
    res = evaluate_case(d01_synthetic())
    for e in res["per_route"].values():
        adv, fav = e["ranges"]["capex"]
        assert adv > e["params"]["capex"] > fav  # adverse capex above base, favourable below, per route


# --- Monte Carlo -------------------------------------------------------------

def test_monte_carlo_refused_outside_synthetic_mode():
    e = _route(evaluate_case(d01_synthetic()), "fuel_gas_substitution")
    rng = {k: tuple(v) for k, v in e["ranges"].items()}
    for mode in (OperatingMode.PUBLIC_SCREENING, OperatingMode.SANITIZED_OPERATOR_REVIEW):
        with pytest.raises(ModeViolation):
            montecarlo.run(mode, e["params"], rng)


def test_monte_carlo_reproducible_and_ordered():
    e = _route(evaluate_case(d01_synthetic()), "fuel_gas_substitution")
    rng = {k: tuple(v) for k, v in e["ranges"].items()}
    a = montecarlo.run(OperatingMode.SYNTHETIC_DEMONSTRATION, e["params"], rng, n=800)
    b = montecarlo.run(OperatingMode.SYNTHETIC_DEMONSTRATION, e["params"], rng, n=800)
    assert a["npv_musd"] == b["npv_musd"]
    assert a["p90_low"] <= a["p50_base"] <= a["p10_high"]  # P90 = low, P10 = high
    assert a["evpi_musd"] >= 0 and all(v >= 0 for v in a["evppi_musd"].values())
    assert "discount_rate" not in a["distributions"]


def test_monte_carlo_samples_stay_inside_ranges():
    e = _route(evaluate_case(d01_synthetic()), "fuel_gas_substitution")
    rng = {k: tuple(v) for k, v in e["ranges"].items()}
    mc = montecarlo.run(OperatingMode.SYNTHETIC_DEMONSTRATION, e["params"], rng, n=500)
    for k, d in mc["distributions"].items():
        assert d["min"] <= d["mode"] <= d["max"]


# --- modes, upload and sanitization -------------------------------------------

def test_synthetic_value_cannot_enter_public_or_operator_case():
    c = operator_template()
    rp = c.recovery.model_copy(update={"fgr_capacity_mmscfd": Quantity(value=3.0, unit="MMscfd",
                                                                        evidence=E.SYNTHETIC)})
    with pytest.raises(ModeViolation):
        evaluate_case(c.model_copy(update={"recovery": rp}))


def test_public_case_cannot_carry_verified_values():
    c = d01_public()
    rp = c.recovery.model_copy(update={"availability": Quantity(value=0.9, unit="fraction", evidence=E.VERIFIED)})
    with pytest.raises(ModeViolation):
        validate_case_mode(c.model_copy(update={"recovery": rp}))


def test_template_round_trips_and_is_blocked():
    t = operator_template()
    again = CaseInput.model_validate_json(t.model_dump_json())
    assert again == t
    r = evaluate_case(again)
    assert r["decision"] == "economics_blocked" and "per_route" not in r
    assert sanitization_issues(again) == []


def test_unknown_keys_are_refused():
    data = json.loads(operator_template().model_dump_json())
    data["latitude"] = 4.5
    with pytest.raises(ValidationError):
        CaseInput.model_validate(data)
    data = json.loads(operator_template().model_dump_json())
    data["recovery"]["availability"]["lat"] = 4.5
    with pytest.raises(ValidationError):
        CaseInput.model_validate(data)


@pytest.mark.parametrize("text", ["Bonga FPSO", "flare at 4.5512 N", "OML 118 header", "longitude of riser"])
def test_identifying_text_is_refused(text):
    c = operator_template()
    assert sanitization_issues(c.model_copy(update={"description": text}))


def test_operator_case_with_values_screens():
    c = d01_synthetic()
    # Re-label every synthetic value as operator-supplied (observed) to mimic a filled, sanitized file.
    data = json.loads(c.model_dump_json().replace('"synthetic"', '"observed"'))
    data["mode"] = "SANITIZED_OPERATOR_REVIEW"
    data["case_id"], data["title"] = "OP-01", "Sanitized operator case"
    data["description"] = "De-identified deepwater unit."
    op = CaseInput.model_validate(data)
    assert sanitization_issues(op) == []
    assert evaluate_case(op)["decision"] == "screened"


# --- exports -------------------------------------------------------------------

@pytest.mark.parametrize("factory", [d01_synthetic, d01_public, o01_onshore_synthetic])
def test_exports_carry_banner_mode_and_run_id(factory):
    c = factory()
    r = evaluate_case(c)
    md, js = export_markdown(c, r), json.loads(export_json(c, r))
    assert BANNER in md and r["mode"] in md and r["run_id"] in md and "Oduduabasi Uwah" in md
    assert js["banner"] == BANNER and js["mode"] == r["mode"] and js["run_id"] == r["run_id"]
    assert "recommended investment" not in md.lower()


# --- onshore transferability ----------------------------------------------------

def test_onshore_case_routes_and_context_gate():
    r = evaluate_case(o01_onshore_synthetic())
    st = {s["route"]: s for s in r["routes"]}
    assert st["export_tie_in"]["status"] == "not_applicable"
    assert "DESTINATION_UNAVAILABLE" in st["mini_lng"]["reasons"]
    assert "COMPRESSION_POWER_INSUFFICIENT" in st["lpg_ngl"]["reasons"]
    assert st["pipeline"]["status"] == "requires_verification"
    assert set(r["per_route"]) == {"gas_to_power", "cng"}
    alloc = r["optimization"]
    total = sum(alloc["allocation_mmscfd"].values()) + alloc["residual_safe_disposal_mmscfd"]
    assert abs(total - 3.8) < 1e-6  # shared FGR capacity is the binding constraint


def test_overall_label_reports_best_route():
    r = evaluate_case(d01_synthetic())
    labels = {e["economics"]["label"] for e in r["per_route"].values()}
    assert "economic_screen_negative" in labels  # export tie-in
    assert r["economics_label"] == "economic_screen_positive_but_sensitive"  # fuel-gas route wins
