"""Verification priority (public mode) and reporting reconciliation.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import math

import pandas as pd
import pytest

from faros_ng.cases import d01_synthetic, synthetic_reconciliation
from faros_ng.core import priority as P
from faros_ng.core import reconcile as R
from faros_ng.core.decision import evaluate_case
from faros_ng.core.economics import npv_of
from faros_ng.countries.ng.archetypes import ARCHETYPES


# --- verification priority ----------------------------------------------------

def test_archetype_break_even_gives_zero_npv():
    for aid in ARCHETYPES:
        be = P.archetype_break_even(aid)
        if be is not None:
            assert abs(npv_of({**P.archetype_params(aid), "q_routine": be})) < 1e-3


def test_deepwater_archetype_matches_d01_fuel_route():
    # D-01's fuel-gas route uses the same register defaults, so the thresholds must agree.
    e = evaluate_case(d01_synthetic())["per_route"]["fuel_gas_substitution"]["economics"]
    assert math.isclose(P.archetype_break_even("DW-FGS"), e["break_even_flow_mmscfd"], rel_tol=1e-4)


def test_priority_levels():
    be = P.archetype_break_even("DW-FGS")
    to_mm3 = lambda mmscfd: mmscfd * 365 / 35.3147  # noqa: E731
    assert P.site_priority(to_mm3(be * 4), 1.0, 1.0, "deepwater")["priority"] == P.HIGH
    assert P.site_priority(to_mm3(be * 1.5), 1.0, 1.0, "deepwater")["priority"] == P.MEDIUM
    assert P.site_priority(to_mm3(be * 0.5), 1.0, 1.0, "deepwater")["priority"] == P.LOW
    assert P.site_priority(to_mm3(be * 4), 0.4, 1.0, "deepwater")["priority"] == P.LOW  # intermittent
    assert P.site_priority(None, 1.0, 1.0, "deepwater")["priority"] == P.NOT_ASSESSED  # not detected, not zero
    assert P.site_priority(to_mm3(10), 1.0, 0.4, "deepwater")["priority"] == P.NOT_ASSESSED  # low coverage
    assert P.site_priority(to_mm3(10), 1.0, 1.0, "unknown")["priority"] == P.NOT_ASSESSED


def test_cost_sensitive_when_capex_close_and_site_fills_package():
    thr = P.archetype_capex_threshold("SW-TIE")
    capex = P.archetype_params("SW-TIE")["capex"]
    assert P.archetype_break_even("SW-TIE") is None and 0.7 <= thr / capex < 1.0
    to_mm3 = lambda mmscfd: mmscfd * 365 / 35.3147  # noqa: E731
    fill = P.fill_flow("SW-TIE")
    big = P.site_priority(to_mm3(fill * 2), 1.0, 1.0, "shallow_water")
    assert big["priority"] == P.COST_SENSITIVE and math.isclose(big["capex_threshold_musd"], thr)
    assert P.site_priority(to_mm3(fill * 0.5), 1.0, 1.0, "shallow_water")["priority"] == P.LOW  # cannot fill it
    assert P.site_priority(to_mm3(fill * 2), 0.4, 1.0, "shallow_water")["priority"] == P.LOW  # intermittent
    # Gas-to-power at the regulated price is far from break-even: stays low, not cost-sensitive.
    assert P.archetype_capex_threshold("ON-G2P") / P.archetype_params("ON-G2P")["capex"] < 0.7


def test_capex_threshold_gives_zero_npv_at_full_use():
    for aid in ARCHETYPES:
        thr = P.archetype_capex_threshold(aid)
        p = {**P.archetype_params(aid), "capex": thr, "q_routine": P.fill_flow(aid) * 1.5}
        assert abs(npv_of(p)) < 1e-6


def test_priority_is_never_an_economic_result():
    out = P.site_priority(500.0, 1.0, 1.0, "deepwater")
    assert not any(k in out for k in ("npv", "npv_musd", "irr"))
    assert "not an economic result" in P.NOTE


def test_overrides_change_threshold_and_evidence():
    base = P.archetype_break_even("DW-FGS")
    cheaper = P.archetype_break_even("DW-FGS", (("DW-FGS", "capex", 8.0),))
    assert cheaper < base
    assert P.evidence_for(()) == "assumed" and P.evidence_for((("DW-FGS", "capex", 8.0),)) == "scenario"
    t = P.archetype_table((("DW-FGS", "capex", 8.0),)).set_index("archetype")
    assert t.loc["DW-FGS", "evidence"] == "scenario" and t.loc["ON-G2P", "evidence"] == "assumed"


def test_site_context_snapshot():
    from faros_ng.ui import SNAP
    c = pd.read_csv(SNAP / "ng_site_context.csv")
    assert len(c) == 476
    assert set(c["asset_context_inferred"]) <= {"onshore", "shallow_water", "deepwater", "unknown"}
    assert (c.loc[c["location"] == "onshore", "asset_context_inferred"] == "onshore").all()
    assert (c["context_evidence"] == "inferred").all()


# --- reconciliation ------------------------------------------------------------

@pytest.mark.parametrize("rep,sat,status", [
    (100, 100, R.CONSISTENT), (125, 100, R.CONSISTENT), (60, 100, R.BELOW), (150, 100, R.ABOVE),
    (5, None, R.SAT_NOT_DETECTED), (None, 40, R.NOT_REPORTED), (None, None, R.BOTH_NONE), (0, None, R.BOTH_NONE),
])
def test_classify(rep, sat, status):
    assert R.classify(rep, sat, 0.30)[0] == status


def test_synthetic_reconciliation_statuses():
    reported, obs = synthetic_reconciliation()
    rec = R.reconcile(reported, obs)
    by_unit = rec.groupby("unit_id")["status"].agg(set).to_dict()
    assert by_unit["SYN-U1"] == {R.CONSISTENT}
    assert by_unit["SYN-U2"] == {R.BELOW}
    assert by_unit["SYN-U3"] == {R.ABOVE}
    assert by_unit["SYN-U4"] == {R.SAT_NOT_DETECTED}
    assert by_unit["SYN-U5"] == {R.NOT_REPORTED}
    assert (rec.loc[rec["status"] == R.SAT_NOT_DETECTED, "satellite_mm3"].isna()).all()  # never zero


def test_satellite_sum_over_linked_sites():
    reported, obs = synthetic_reconciliation()
    rec = R.reconcile(reported, obs)
    row = rec[(rec["unit_id"] == "SYN-U1") & (rec["year"] == 2024)].iloc[0]
    assert row["satellite_mm3"] == 120.0 and row["linked_sites"] == 2 and row["independent_lineages"] == 2


def test_upload_screen_refuses_identifying_units_and_unknown_sites():
    csv = ("unit_id,year,reported_flare_volume_mm3,evidence,linked_flare_site_ids\n"
           "Bonga FPSO,2025,10,observed,wb2026:s_3861\n"
           "UNIT-B,2025,10,synthetic,wb2026:s_3861\n"
           "UNIT-C,2025,10,observed,wb2026:nope\n")
    _, issues = R.parse_reported(csv, {"wb2026:s_3861"})
    assert any("not de-identified" in i for i in issues)
    assert any("evidence must be" in i for i in issues)
    assert any("unknown flare site id" in i for i in issues)


def test_upload_screen_refuses_extra_columns():
    csv = ("unit_id,year,reported_flare_volume_mm3,evidence,linked_flare_site_ids,latitude\n"
           "UNIT-A,2025,10,observed,wb2026:s_3861,4.5\n")
    _, issues = R.parse_reported(csv, {"wb2026:s_3861"})
    assert any("unknown columns" in i for i in issues)


def test_clean_upload_accepted():
    csv = R.template_csv().replace("wb2026:s_0000;wb2026:s_0001", "wb2026:s_3861").replace(",,", ",12.5,")
    df, issues = R.parse_reported(csv, {"wb2026:s_3861"})
    assert issues == [] and df["reported_flare_volume_mm3"].iloc[0] == 12.5
