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


def export_reconciliation_markdown(rec, summ: dict, mode: str, tolerance: float, tolerance_evidence: str) -> str:
    L = ["# FAROS-NG reporting reconciliation note", "", f"> **{BANNER}**", "",
         f"Mode: **{mode}** · exported {date.today().isoformat()} · screening tolerance ±{tolerance:.0%} "
         f"({tolerance_evidence})", "",
         "Reported flare volumes compared with public satellite estimates (World Bank GGFT 2026, VIIRS lineage) "
         "for the flare sites each unit links to. FAROS does not decide which number is right. It shows where "
         "the two disagree by more than the tolerance, so Tier 2/3 measurement effort goes there first.", "",
         f"Unit-years: {summ['unit_years']} · reported total {summ['reported_total_mm3']:.1f} million m³ · "
         f"satellite total {summ['satellite_total_mm3']:.1f} million m³", "",
         "| Unit | Year | Reported | Satellite | Ratio | Status | Action |", "|---|---|---|---|---|---|---|"]
    for r in rec.itertuples():
        L.append(f"| {r.unit_id} | {r.year} | {_fmt(r.reported_mm3, '.1f', none='not reported')} | "
                 f"{_fmt(r.satellite_mm3, '.1f', none=r.satellite_status)} | "
                 f"{_fmt(r.ratio_reported_to_satellite, '.2f', none='-')} | {r.status} | {r.action} |")
    L += ["", "---", f"{CREDIT}. {BANNER}"]
    return "\n".join(L)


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


def export_screening_csv(table, year: int, mode: str, window: int, priority_evidence: str) -> str:
    """Screening candidates as CSV. Header lines start with '#' so the banner travels with the data."""
    head = [
        f"# FAROS-NG national screening export: {year}",
        f"# {BANNER}",
        f"# Mode: {mode} · persistence window {window} years · priority evidence: {priority_evidence} · "
        f"exported {date.today().isoformat()}",
        "# Flare data: World Bank Global Gas Flaring Tracker, 23 June 2026 release (site-level 2012-2025). "
        "Labels are indicative; proximity is not attribution; priority is not an economic result.",
        f"# {CREDIT}",
    ]
    return "\n".join(head) + "\n" + table.to_csv(index=False)


def export_screening_markdown(table, year: int, mode: str, window: int, priority_evidence: str,
                              volume_col: str) -> str:
    total = table[volume_col].sum()
    L = [f"# FAROS-NG national screening summary: {year}", "", f"> **{BANNER}**", "",
         f"Mode: **{mode}** · persistence window {window} years · exported {date.today().isoformat()}", "",
         f"- Sites detected: {len(table)} · volume {total / 1000:.2f} bcm (World Bank GGFT 2026, retrieved)",
         ""]
    if "priority" in table:
        L += ["## Verification priority (not an economic result; evidence: " + priority_evidence + ")", "",
              "| Priority | Sites | Volume (million m³) | Share |", "|---|---|---|---|"]
        g = table.groupby("priority")[volume_col].agg(["size", "sum"])
        for lvl in ("high", "medium", "cost_sensitive", "low", "not_assessed"):
            if lvl in g.index:
                L.append(f"| {lvl} | {int(g.loc[lvl, 'size'])} | {g.loc[lvl, 'sum']:,.0f} | "
                         f"{g.loc[lvl, 'sum'] / total:.0%} |")
        L.append("")
    L += ["## Ten largest detected sites (ordered by volume only; not a recommendation)", "",
          "| Site | Location | Volume (million m³) | Persistence | Priority |", "|---|---|---|---|---|"]
    for r in table.sort_values(volume_col, ascending=False).head(10).itertuples():
        d = r._asdict()
        L.append(f"| {d['flare_site_id']} | {d['location']} | {d[volume_col]:,.1f} | "
                 f"{d.get('persistence', float('nan')):.2f} | {d.get('priority', '-')} |")
    L += ["", "Labels and operator names are the tracker's indicative source labels; proximity is not attribution.",
          "", "---", f"{CREDIT}. {BANNER}"]
    return "\n".join(L)
