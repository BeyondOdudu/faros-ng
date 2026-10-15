"""Print every figure quoted in docs/spe_note.md so the note can be checked against the engine.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import json

import pandas as pd

from faros_ng.cases import d01_public, d01_synthetic, o01_onshore_synthetic, synthetic_reconciliation
from faros_ng.core import montecarlo
from faros_ng.core import reconcile as R
from faros_ng.core.decision import evaluate_case
from faros_ng.core.evidence import OperatingMode
from faros_ng.core.persistence import annual_persistence
from faros_ng.core.priority import archetype_break_even, portfolio
from faros_ng.countries.ng.archetypes import ARCHETYPES
from faros_ng.data.adapters import tropomi_gee
from faros_ng.data.adapters.worldbank import complete_site_years
from faros_ng.ui import SNAP


def main() -> None:
    obs = pd.read_csv(SNAP / "ng_worldbank_2026_observations.csv")
    ctx = pd.read_csv(SNAP / "ng_site_context.csv")
    y = obs[obs.year == 2025]
    print("sites", obs.flare_site_id.nunique(), "| 2025 detected", int(y.value.notna().sum()),
          "| 2025 bcm", round(y.value.sum() / 1000, 2),
          "| non-detections 2012-2025", int((obs.missing == "not_detected_during_valid_observation").sum()))
    print("context", ctx.asset_context_inferred.value_counts().to_dict(), "| conflicts", int(ctx.label_depth_conflict.sum()))
    pers = annual_persistence(complete_site_years(obs), range(2021, 2026))
    pf = portfolio(y, pers, ctx)
    det = pf[pf.value.notna()]
    print(det.groupby(["asset_context_inferred", "priority"]).agg(n=("flare_site_id", "size"),
                                                                    mm3=("value", "sum")).round(0).to_string())
    print(det.groupby("priority").agg(n=("flare_site_id", "size"), mm3=("value", "sum")).round(0).to_string())
    print("high share of 2025 volume", round(det[det.priority == "high"].value.sum() / det.value.sum(), 3))
    print("archetype BE", {a: archetype_break_even(a) for a in ARCHETYPES})
    for r in tropomi_gee.load_snapshot():
        print("tropomi", r["label"], round(r["onshore"]["cell_fraction_with_retrieval"], 3),
              round(r["offshore"]["cell_fraction_with_retrieval"], 3))

    pub = evaluate_case(d01_public())
    print("D-01 public:", pub["headline"])
    syn = evaluate_case(d01_synthetic())
    for rid, e in syn["per_route"].items():
        ec = e["economics"]
        print(rid, ec["label"], "NPV", round(ec["npv_musd"], 2), "IRR", ec["irr"] and round(ec["irr"], 3),
              "PB", ec["payback_years"] and round(ec["payback_years"], 1), "BEq", ec["break_even_flow_mmscfd"],
              "BEp", ec["break_even_fuel_value_usd_mmbtu"],
              "stress", {k: round(v["npv_musd"], 2) for k, v in ec["stress"].items()},
              "verify", e["verification_priorities"],
              "thresholds", {v["parameter"]: v["decision_threshold"] for v in e["voi"] if v["decision_threshold"]})
        print("   emissions", round(e["emissions"]["net_co2_avoided_t_per_year"]),
              round(e["emissions"]["abatement_cost_usd_per_t"] or 0, 1))
    e = syn["per_route"]["fuel_gas_substitution"]
    mc = montecarlo.run(OperatingMode.SYNTHETIC_DEMONSTRATION, e["params"], {k: tuple(v) for k, v in e["ranges"].items()})
    print("MC", {k: round(mc[k], 3) for k in ("p90_low", "p50_base", "p10_high", "p_npv_negative", "evpi_musd")},
          {k: round(v, 3) for k, v in mc["evppi_musd"].items()})
    o = evaluate_case(o01_onshore_synthetic())
    print("O-01", o["economics_label"], {k: round(v["economics"]["npv_musd"], 2) for k, v in o["per_route"].items()},
          json.dumps(o["optimization"]))
    rep, sat = synthetic_reconciliation()
    print("recon", R.summary(R.reconcile(rep, sat)))


if __name__ == "__main__":
    main()
