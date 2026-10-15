"""Attribution alternatives, maintenance scenario, prices, adapters and screening exports.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import math

import pandas as pd
import pytest

from faros_ng.cases import d01_synthetic, o01_onshore_synthetic
from faros_ng.core.attribution import candidates
from faros_ng.core.decision import evaluate_case
from faros_ng.core.evidence import EvidenceClass as E
from faros_ng.core.export import export_screening_csv, export_screening_markdown
from faros_ng.core.maintenance import maintenance_scenario
from faros_ng.core.missingness import Missing
from faros_ng.core.schemas import BANNER, Quantity
from faros_ng.countries.ng import prices
from faros_ng.data.adapters import era5_gee, nosdra, vnf_deferred

ASSETS = pd.DataFrame({"asset": ["A", "B", "C", "D"], "operator": ["x", "y", "z", "w"],
                       "lat": [4.50, 4.52, 4.60, 6.00], "lon": [6.00, 6.02, 6.10, 7.50]})


# --- attribution alternatives ---------------------------------------------------

def test_alternatives_ordered_by_distance_and_capped():
    d = candidates(4.50, 6.00, ASSETS, k=3, max_km=25)
    assert list(d["asset"]) == ["A", "B", "C"]  # D is ~220 km away
    assert d["distance_km"].is_monotonic_increasing
    assert (d["note"] == "indicative alternative; proximity is not attribution").all()
    assert "rank" not in d.columns and "selected" not in d.columns  # never an authority ranking or pick


def test_alternatives_flag_source_label():
    d = candidates(4.50, 6.00, ASSETS, source_label="C")
    assert d.set_index("asset").loc["C", "matches_source_label"]
    assert not d.set_index("asset").loc["A", "matches_source_label"]


def test_site_itself_is_excluded_so_label_is_never_self_confirming():
    pts = pd.DataFrame({"asset": ["Own", "Other"], "operator": ["x", "y"], "lat": [4.50, 4.55],
                        "lon": [6.00, 6.05], "flare_site_id": ["s_self", "s_2"]})
    d = candidates(4.50, 6.00, pts, source_label="Own", exclude_site_id="s_self")
    assert list(d["asset"]) == ["Other"] and not d["matches_source_label"].any()


def test_dispersed_label_uses_nearest_neighbour_not_centroid():
    pts = pd.DataFrame({"asset": ["L", "L", "M"], "operator": ["x", "x", "y"], "lat": [4.51, 5.40, 4.60],
                        "lon": [6.00, 6.90, 6.00], "flare_site_id": ["a", "b", "c"]})
    d = candidates(4.50, 6.00, pts).set_index("asset")
    assert d.loc["L", "distance_km"] < 2 and d.loc["L", "nearest_labelled_site"] == "a"


def test_no_alternative_returns_empty_not_nearest():
    assert candidates(4.50, 6.00, ASSETS.iloc[[3]], max_km=25).empty


def test_asset_candidates_have_no_placeholder_labels():
    from faros_ng.ui import SNAP
    c = pd.read_csv(SNAP.parents[1] / "countries" / "ng" / "asset_candidates.csv")
    assert "*" not in set(c["asset"]) and c["asset"].notna().all()
    assert (c["evidence"] == "inferred").all()


# --- maintenance scenario -----------------------------------------------------------

P = dict(q_routine=2.0, capture_efficiency=0.9, fgr_capacity=3.0, demand=4.0, conditioning_efficiency=0.95,
         availability=0.92, lhv_recovered=1150.0, lhv_reference=1000.0, fuel_value=4.0,
         power_kw_per_mmscfd=180.0, power_cost=60.0, opex=0.9, capex=12.0, discount_rate=0.10, life_years=10)


def test_maintenance_uses_only_spare_room():
    m = maintenance_scenario(P, Quantity(value=1.0, unit="MMscfd", evidence=E.SYNTHETIC))
    # routine captured 1.8; spare capacity 1.2; spare destination 4/0.95-1.8 = 2.41; capturable 0.9
    assert math.isclose(m["q_captured_mmscfd"], 0.9)
    assert m["controlling_constraint"] == "maintenance_capturable"
    assert m["incremental_npv_musd"] > 0 and m["evidence"] == "scenario"


def test_maintenance_not_blended_into_routine_economics():
    r = evaluate_case(d01_synthetic())
    e = r["per_route"]["fuel_gas_substitution"]
    assert "maintenance_scenario" in e
    # Routine economics are computed from routine flow only.
    assert math.isclose(e["params"]["q_routine"], 4.0)


def test_maintenance_missing_is_not_calculated():
    m = maintenance_scenario(P, Quantity.absent("MMscfd", Missing.WITHHELD))
    assert m["status"] == "not_calculated"


def test_maintenance_zero_headroom_reports_zero_with_constraint():
    m = maintenance_scenario({**P, "q_routine": 6.0}, Quantity(value=1.0, unit="MMscfd", evidence=E.SYNTHETIC))
    assert m["q_captured_mmscfd"] == 0.0 and m["controlling_constraint"] == "spare_recovery_capacity"


# --- prices ----------------------------------------------------------------------------

def test_gas_to_power_uses_dated_regulated_price():
    ref = prices.REFERENCES["ng_domestic_base_price_power"]
    assert ref["evidence"] == "retrieved" and ref["effective"] == "2026-04-01"
    r = evaluate_case(o01_onshore_synthetic())
    route = next(x for x in o01_onshore_synthetic().routes if x.route.value == "gas_to_power")
    assert route.fuel_value_usd_per_mmbtu.value == ref["value"]
    assert route.fuel_value_usd_per_mmbtu.evidence == E.RETRIEVED
    assert r["per_route"]["gas_to_power"]["economics"]["label"] == "economic_screen_negative"


def test_no_penalty_or_carbon_price_in_price_pack():
    keys = " ".join(list(prices.REFERENCES) + list(prices.SCENARIOS)).lower()
    for word in ("penalt", "fine", "carbon", "credit", "fee"):
        assert word not in keys


# --- adapters ------------------------------------------------------------------------------

@pytest.mark.parametrize("u,v,frm", [(0, -5, 0.0), (-5, 0, 90.0), (0, 5, 180.0), (5, 0, 270.0)])
def test_wind_direction_from(u, v, frm):
    assert math.isclose(era5_gee.wind_from_deg(u, v), frm, abs_tol=1e-9)
    assert math.isclose(era5_gee.wind_speed(u, v), 5.0)


def test_nosdra_record_is_viirs_and_not_available():
    rec = nosdra.record()
    assert rec["lineage_group"] == "VIIRS" and rec["status"] == "not_available"


def test_vnf_is_deferred_and_guards_licence(monkeypatch):
    monkeypatch.delenv(vnf_deferred.LICENCE_ENV, raising=False)
    assert not vnf_deferred.in_use()
    with pytest.raises(vnf_deferred.VNFDeferred):
        vnf_deferred.load_nightly()
    with pytest.raises(PermissionError):
        vnf_deferred.check_public_profile_step(1, internal_or_static=False)
    vnf_deferred.check_public_profile_step(1, internal_or_static=True)
    vnf_deferred.check_public_profile_step(7, internal_or_static=False)


def test_vnf_raw_dir_is_gitignored():
    from pathlib import Path
    gi = (Path(__file__).resolve().parents[1] / ".gitignore").read_text()
    assert "faros_ng/data/snapshots/raw/vnf/" in gi


# --- screening exports --------------------------------------------------------------------------

def test_screening_exports_carry_banner_and_mode():
    t = pd.DataFrame({"flare_site_id": ["wb2026:s_1", "wb2026:s_2"], "location": ["onshore", "offshore"],
                      "value": [10.0, 5.0], "persistence": [1.0, 0.6], "priority": ["high", "low"]})
    csv = export_screening_csv(t, 2025, "PUBLIC_SCREENING", 5, "assumed")
    assert BANNER in csv and "PUBLIC_SCREENING" in csv and "Oduduabasi Uwah" in csv
    assert pd.read_csv(__import__("io").StringIO(csv), comment="#").shape == (2, 5)
    md = export_screening_markdown(t, 2025, "PUBLIC_SCREENING", 5, "assumed", "value")
    assert BANNER in md and "not an economic result" in md and "recommended investment" not in md.lower()
