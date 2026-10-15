"""Recovery scenario lab: the governing chain for one case, with economics hidden until admitted.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pydantic import ValidationError

from faros_ng.audit import record
from faros_ng.cases import ALL_CASES, operator_template
from faros_ng.core import montecarlo
from faros_ng.core.case import CaseInput
from faros_ng.core.decision import evaluate_case
from faros_ng.core.evidence import ModeViolation, OperatingMode
from faros_ng.core.export import export_json, export_markdown
from faros_ng.core.routes import ROUTE_LABELS
from faros_ng.core.sanitize import sanitization_issues, validate_case_mode
from faros_ng.core.voi import COULD_CHANGE
from faros_ng.ui import footer, header

mode = header("Recovery scenario lab")

cases = {name: fn() for name, fn in ALL_CASES.items()}
available = {n: c for n, c in cases.items() if c.mode == mode}

# --- Sanitized operator review: upload a de-identified case (kept in this session only) -----------------
if mode == OperatingMode.SANITIZED_OPERATOR_REVIEW:
    with st.expander("Load a sanitized operator case", expanded="operator_case" not in st.session_state):
        st.markdown("Download the template, fill in values (set `value`, set `missing` to null, choose an "
                    "`evidence` class), then upload it. The file is held in this browser session only and is never "
                    "written to disk. Names, coordinates and licence numbers are refused.")
        st.download_button("Download blank template (JSON)", operator_template().model_dump_json(indent=2),
                           file_name="faros_operator_case_template.json", mime="application/json")
        up = st.file_uploader("Sanitized case (JSON)", type=["json"])
        if up is not None:
            try:
                uploaded = CaseInput.model_validate_json(up.getvalue())
                if uploaded.mode != OperatingMode.SANITIZED_OPERATOR_REVIEW:
                    raise ModeViolation(f"file is {uploaded.mode.value}; only SANITIZED_OPERATOR_REVIEW "
                                        "cases load here")
                validate_case_mode(uploaded)
                issues = sanitization_issues(uploaded)
                if issues:
                    st.error("Refused: the file is not sanitized.\n\n" + "\n".join(f"- {i}" for i in issues))
                    record("operator_upload_refused", mode.value, reason="sanitization", n_issues=len(issues))
                else:
                    st.session_state["operator_case"] = uploaded
                    st.success(f"Loaded {uploaded.case_id}.")
            except (ValidationError, ModeViolation, ValueError) as exc:
                st.error(f"Refused: {exc}")
                record("operator_upload_refused", mode.value, reason=exc.__class__.__name__)
    if "operator_case" in st.session_state:
        oc = st.session_state["operator_case"]
        available = {f"{oc.case_id} (uploaded)": oc, **available}

if not available:
    st.info(f"No case is loaded for {mode.value}. Values never cross modes: switch mode in the sidebar, "
            "or (operator review) load a sanitized case file.")
    footer()
    st.stop()

name = st.selectbox("Case", list(available))
case = available[name]
try:
    res = evaluate_case(case)
except ModeViolation as exc:
    st.error(f"Refused: {exc}")
    footer()
    st.stop()
if st.session_state.get("_last_logged") != res["run_id"]:
    record("evaluate_case", mode.value, case_id=case.case_id, run_id=res["run_id"], decision=res["decision"],
           economics_label=res["economics_label"], engine_version=res["engine_version"],
           assumption_version=res["assumption_version"])
    st.session_state["_last_logged"] = res["run_id"]
st.caption(f"{case.description}  \nrun_id `{res['run_id'][:16]}…` · engine {res['engine_version']} · "
           f"assumptions {res['assumption_version']}")

e1, e2, _ = st.columns([1, 1, 2])
stem = f"faros_{case.case_id}_{mode.value.lower()}_{res['run_id'][:8]}"
e1.download_button("Report .md", export_markdown(case, res), file_name=f"{stem}.md", icon=":material/download:",
                   use_container_width=True,
                   on_click=record, args=("export_markdown", mode.value), kwargs={"run_id": res["run_id"]})
e2.download_button("Full run .json", export_json(case, res), file_name=f"{stem}.json", icon=":material/download:",
                   use_container_width=True,
                   on_click=record, args=("export_json", mode.value), kwargs={"run_id": res["run_id"]})

ICON = {"pass": "✅", "unknown": "❔", "fail": "⛔"}

# --- Decision headline ------------------------------------------------------
label = res["economics_label"]
if res["decision"] == "rejected":
    st.error(res["headline"])
elif res["decision"] == "economics_blocked":
    st.warning(res["headline"])
    for grp in res["required_confirmations"]:
        st.markdown(f"**{grp['group']}**")
        st.markdown("\n".join(f"- {i}" for i in grp["items"]))
else:
    st.success(f"{res['headline']}  \nResult label: `{label}`")

# --- Gates --------------------------------------------------------------------
g1, g2 = st.columns(2)
with g1:
    st.subheader("1 · Safety gate (non-compensatory)")
    for g in res["safety"]["gates"]:
        st.markdown(f"{ICON[g['state']]} {g['label']} · *{g['evidence']}*")
with g2:
    st.subheader("2 · Verification gate")
    for g in res["verification"]["gates"]:
        st.markdown(f"{ICON[g['state']]} {g['label']} · *{g['evidence']}*")

st.subheader("3 · Flare-duty classification")
st.dataframe(pd.DataFrame(res["duty"]["rows"]), hide_index=True, use_container_width=True)
er = res["duty"]["eligible_routine"]
st.caption(f"Eligible routine flow: {er['value'] if er['missing'] is None else er['missing']} MMscfd "
           f"({er['evidence']}). Maintenance is a separate scenario; upset, emergency, purge and pilot are "
           "excluded and safety-locked.")

st.subheader("4 · Route screen")
rt = pd.DataFrame([{"route": r["label"], "status": r["status"], "reason codes": ", ".join(r["reasons"]),
                    "conditions": "; ".join(r["conditions"]), "enabler": r["is_enabler"]} for r in res["routes"]])
st.dataframe(rt, hide_index=True, use_container_width=True)

if res["decision"] != "screened":
    st.info("Economics are hidden until a route is admitted through every gate.")
    footer()
    st.stop()

# --- Economics (admitted routes only) ----------------------------------------
st.subheader("5 · Flow balance and screening economics")
tabs = st.tabs([ROUTE_LABELS.get(k, k) for k in res["per_route"]])
for tab, (rid, e) in zip(tabs, res["per_route"].items()):
    with tab:
        ec = e["economics"]
        if ec.get("label") == "not_calculated":
            st.warning("Economics not calculated: " + "; ".join(ec["missing"]))
            continue
        b = ec["bridge"]
        if e["conditions"]:
            st.markdown("**Conditional on:** " + "; ".join(e["conditions"]))
        m = st.columns(5)
        m[0].metric("NPV (MUSD)", f"{ec['npv_musd']:.1f}")
        m[1].metric("IRR", "n/a" if ec["irr"] is None else f"{ec['irr']:.1%}")
        m[2].metric("Payback (yr)", "n/a" if ec["payback_years"] is None else f"{ec['payback_years']:.1f}")
        m[3].metric("Break-even routine flow", "not reached" if ec["break_even_flow_mmscfd"] is None
                    else f"{ec['break_even_flow_mmscfd']:.2f} MMscfd")
        m[4].metric("Break-even fuel value", "not reached" if ec["break_even_fuel_value_usd_mmbtu"] is None
                    else f"${ec['break_even_fuel_value_usd_mmbtu']:.2f}/MMBtu")
        st.caption(f"Label `{ec['label']}` · evidence class of result: **{ec['evidence']}** · "
                   f"controlling constraint: **{b['controlling_constraint']}** · regulatory cost included: "
                   f"{ec['regulatory_cost_included']} · carbon credit included: {ec['carbon_credit_included']}")

        f = e["flow"]
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Flow balance (MMscfd)**")
            st.dataframe(pd.DataFrame([
                ("Eligible routine", f["q_routine"]["value"]),
                ("Captured", f["q_captured"]["value"]),
                ("Delivered", f["q_delivered"]["value"]),
                ("Unrecovered (still flared)", f["q_unrecovered"]["value"]),
                ("Conditioning reject (flared)", f["q_conditioning_reject"]["value"]),
            ], columns=["term", "MMscfd"]), hide_index=True, use_container_width=True)
            st.caption(f"Balance residual: {f['balance_residual']:.1e}. Availability applied once to annual "
                       f"delivered volume: {f['annual_delivered_mmscf']['value']:.0f} MMscf/yr.")
        with c2:
            st.markdown("**Value bridge (energy basis, MUSD/yr)**")
            wf = go.Figure(go.Waterfall(
                x=["Gross energy value", "Recovery power", "OPEX", "Net annual"],
                measure=["absolute", "relative", "relative", "total"],
                y=[b["gross_value_musd"], -b["recovery_power_cost_musd"], -b["opex_musd"], 0]))
            wf.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0))
            st.plotly_chart(wf, use_container_width=True, key=f"wf_{rid}")
            st.caption(f"{b['annual_delivered_mmscf']:.0f} MMscf/yr × LHV ratio {b['lhv_ratio']:.2f} → "
                       f"{b['energy_mmbtu']:,.0f} MMBtu/yr")

        st.markdown("**One-way tornado (NPV, MUSD)**")
        t = pd.DataFrame(ec["tornado"])
        if len(t):
            base = ec["npv_musd"]
            fig = go.Figure()
            fig.add_bar(y=t["parameter"], x=t["npv_at_low"] - base, base=base, orientation="h",
                        name="adverse value")
            fig.add_bar(y=t["parameter"], x=t["npv_at_high"] - base, base=base, orientation="h",
                        name="favourable value")
            fig.add_vline(x=0, line_color="black", line_width=2, annotation_text="NPV = 0")
            fig.add_vline(x=base, line_dash="dot", annotation_text="base")
            fig.update_layout(barmode="overlay", height=320, yaxis_autorange="reversed",
                              margin=dict(l=0, r=0, t=10, b=0))
            st.plotly_chart(fig, use_container_width=True, key=f"t_{rid}")

        st.markdown("**Stress cases** (probability not assigned)")
        st.dataframe(pd.DataFrame([{"case": v["label"], "NPV (MUSD)": round(v["npv_musd"], 2),
                                    "IRR": None if v["irr"] is None else round(v["irr"], 3),
                                    "payback (yr)": None if v["payback_years"] is None else round(v["payback_years"], 1)}
                                   for v in ec["stress"].values()]), hide_index=True, use_container_width=True)

        st.markdown("**Value of information: where verification money can change the decision**")
        voi = pd.DataFrame(e["voi"] or [{"parameter": None, "unit": None, "base_value": None,
                                         "adverse_value": None, "favourable_value": None,
                                         "decision_threshold": None, "status": "not_calculated",
                                         "verification_action": "no stress ranges supplied"}])
        could = voi[voi["status"] == COULD_CHANGE]["parameter"].tolist()
        cannot = [x for x in voi[voi["status"] != COULD_CHANGE]["parameter"].tolist() if x]
        if could:
            st.markdown("Can flip the screening result inside its range, so worth confirming first: **"
                        + ", ".join(e["verification_priorities"] or could) + "**.")
        else:
            st.markdown("No single input can flip the screening result inside its stated range. Verification "
                        "spend on this route alone cannot change the decision.")
        if cannot:
            st.caption("No decision change within range: " + ", ".join(cannot))
        st.dataframe(voi[["parameter", "unit", "base_value", "adverse_value", "favourable_value",
                          "decision_threshold", "status", "verification_action"]].rename(
                         columns={"decision_threshold": "NPV = 0 at"}),
                     hide_index=True, use_container_width=True,
                     column_config={c: st.column_config.NumberColumn(format="%.3g")
                                    for c in ("base_value", "adverse_value", "favourable_value", "NPV = 0 at")})

        if mode == OperatingMode.SYNTHETIC_DEMONSTRATION:
            if st.toggle("Monte Carlo (synthetic demonstration only)", key=f"mc_{rid}"):
                mc = montecarlo.run(mode, e["params"], {k: tuple(v) for k, v in e["ranges"].items()})
                m = st.columns(5)
                m[0].metric("P90 (low), MUSD", f"{mc['p90_low']:.1f}")
                m[1].metric("P50, MUSD", f"{mc['p50_base']:.1f}")
                m[2].metric("P10 (high), MUSD", f"{mc['p10_high']:.1f}")
                m[3].metric("P(NPV < 0)", f"{mc['p_npv_negative']:.0%}")
                m[4].metric("EVPI (MUSD)", f"{mc['evpi_musd']:.2f}")
                h = go.Figure(go.Histogram(x=mc["npv_musd"], nbinsx=60))
                h.add_vline(x=0, line_color="black", line_width=2, annotation_text="NPV = 0")
                h.update_layout(height=260, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="NPV (MUSD)",
                                yaxis_title="samples")
                st.plotly_chart(h, use_container_width=True, key=f"mc_h_{rid}")
                st.dataframe(pd.DataFrame([{"parameter": k, "EVPPI (MUSD)": round(v, 3),
                                            **{f"tri {a}": round(mc['distributions'][k][a], 4)
                                               for a in ("min", "mode", "max")}}
                                           for k, v in mc["evppi_musd"].items()]),
                             hide_index=True, use_container_width=True)
                st.caption(f"n = {mc['n']}, seed {mc['seed']}, correlations {mc['correlations']}. "
                           + mc["note"] + " P90 = low, P10 = high (petroleum convention).")

        ms = e.get("maintenance_scenario") or {}
        st.markdown("**Maintenance flaring: separate scenario** (not added to the routine economics above)")
        if ms.get("status") != "scenario":
            st.caption(f"{ms.get('status', 'not_calculated')}: {ms.get('reason', '')}")
        else:
            mc1, mc2, mc3 = st.columns(3)
            mc1.metric("Maintenance flow", f"{ms['q_maintenance_mmscfd']:.2f} MMscfd")
            mc2.metric("Recoverable with spare room", f"{ms['q_captured_mmscfd']:.2f} MMscfd")
            mc3.metric("Incremental NPV (MUSD)", f"{ms['incremental_npv_musd']:.2f}")
            lim = ms["limits_mmscfd"]
            st.caption(f"Limited by **{ms['controlling_constraint'].replace('_', ' ')}** (capturable "
                       f"{lim['maintenance_capturable']:.2f}, spare recovery capacity "
                       f"{lim['spare_recovery_capacity']:.2f}, spare destination headroom "
                       f"{lim['spare_destination_headroom']:.2f} MMscfd). {ms['caveat']}")

        em = e["emissions"]
        st.markdown("**Emissions ledger** (illustrative CO₂-only)")
        st.dataframe(pd.DataFrame([
            ("Baseline (captured gas flared)", em["baseline_tco2_per_year"]),
            ("Project (reject flared + recovery power)", em["project_tco2_per_year"]),
            ("Net CO₂ avoided", em["net_co2_avoided_t_per_year"]),
        ], columns=["term", "tCO₂/yr"]), hide_index=True, use_container_width=True,
            column_config={"tCO₂/yr": st.column_config.NumberColumn(format="%.0f")})
        ac = em["abatement_cost_usd_per_t"]
        st.caption(f"Abatement cost: {'n/a' if ac is None else f'{ac:,.0f} USD/tCO₂ (negative = net saving)'} · "
                   f"carbon-credit eligibility: {em['carbon_credit_eligibility']}")

if res.get("optimization"):
    st.subheader("6 · Allocation between competing admitted routes (LP)")
    o = res["optimization"]
    st.dataframe(pd.DataFrame([{"route": ROUTE_LABELS.get(k, k), "allocated MMscfd": round(v, 3)}
                               for k, v in o["allocation_mmscfd"].items()]
                              + [{"route": "Residual safe disposal (flare)",
                                  "allocated MMscfd": round(o["residual_safe_disposal_mmscfd"], 3)}]),
                 hide_index=True, use_container_width=True)
    st.caption(f"Solver: {o['solver']}. The LP shares captured gas between routes assumed already built "
               "(operating allocation by net value per MMscfd). Each route's standalone economics above carry the "
               "shared enabler cost. Any gas no route can take goes to the residual safe-disposal term.")

footer()
