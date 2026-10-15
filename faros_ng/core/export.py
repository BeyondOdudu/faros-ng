"""Exports. Every export carries the banner, operating mode, run_id and credit.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import json
from datetime import date

from .schemas import BANNER, CREDIT, SUBTITLE


def export_json(case, result: dict) -> str:
    payload = {
        "banner": BANNER,
        "mode": result["mode"],
        "run_id": result["run_id"],
        "credit": CREDIT,
        "exported": date.today().isoformat(),
        "case": case.model_dump(mode="json"),
        "result": {k: v for k, v in result.items() if k != "banner"},
    }
    return json.dumps(payload, indent=2, default=str)


def _fmt(x, spec=".2f", unit="", none="not reached"):
    return none if x is None else f"{format(x, spec)}{unit}"


def export_markdown(case, result: dict) -> str:
    L = [
        f"# FAROS-NG screening summary: {case.title}",
        "",
        f"> **{BANNER}**",
        "",
        f"*{SUBTITLE}*  ",
        f"Mode: **{result['mode']}** · run_id `{result['run_id']}` · engine {result['engine_version']} · "
        f"assumptions {result['assumption_version']} · exported {date.today().isoformat()}",
        "",
        f"## Decision: {result['decision']}",
        "",
        result["headline"],
        "",
    ]
    for g in result.get("required_confirmations", []):
        L.append(f"**{g['group']}**")
        L += [f"- {i}" for i in g["items"]]
        L.append("")
    L += ["## Route screen", "", "| Route | Status | Reason codes |", "|---|---|---|"]
    L += [f"| {r['label']} | {r['status']} | {', '.join(r['reasons']) or '-'} |" for r in result["routes"]]
    L.append("")
    for rid, e in (result.get("per_route") or {}).items():
        ec = e["economics"]
        if ec.get("label") == "not_calculated":
            continue
        L += [f"## Screening economics: {rid}", "",
              f"- Label: `{ec['label']}` (evidence class: {ec['evidence']})",
              f"- NPV {_fmt(ec['npv_musd'], '.1f')} MUSD · IRR {_fmt(ec['irr'], '.1%', none='undefined')} · "
              f"payback {_fmt(ec['payback_years'], '.1f', ' yr')}",
              f"- Break-even routine flow {_fmt(ec['break_even_flow_mmscfd'], '.2f', ' MMscfd')} · break-even "
              f"fuel value {_fmt(ec['break_even_fuel_value_usd_mmbtu'], '.2f', ' USD/MMBtu')}",
              f"- Stress (probability not assigned): low {_fmt(ec['stress']['low']['npv_musd'], '.1f')}, base "
              f"{_fmt(ec['stress']['base']['npv_musd'], '.1f')}, high {_fmt(ec['stress']['high']['npv_musd'], '.1f')} MUSD",
              f"- Regulatory cost included: {ec['regulatory_cost_included']} · carbon credit included: "
              f"{ec['carbon_credit_included']}"]
        if e.get("conditions"):
            L.append("- Conditional on: " + "; ".join(e["conditions"]))
        pri = e.get("verification_priorities") or []
        if pri:
            L.append("- Verify first (can change the decision): " + ", ".join(pri))
        L.append("")
    L += ["---", f"{CREDIT}. {BANNER}"]
    return "\n".join(L)
