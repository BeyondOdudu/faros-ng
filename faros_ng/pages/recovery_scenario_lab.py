"""Recovery scenario lab: the governing chain for one case, with economics hidden until admitted.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from faros_ng.audit import record
from faros_ng.cases import ALL_CASES
from faros_ng.core.decision import evaluate_case
from faros_ng.core.evidence import OperatingMode
from faros_ng.core.routes import ROUTE_LABELS
from faros_ng.ui import footer, header

mode = header("Recovery scenario lab")

cases = {name: fn() for name, fn in ALL_CASES.items()}
available = {n: c for n, c in cases.items() if c.mode == mode}
if not available:
    st.info(f"No case is loaded for {mode.value}. Values never cross modes: switch mode in the sidebar, "
            "or (operator review) load a sanitized case file.")
    footer()
    st.stop()

name = st.selectbox("Case", list(available))
case = available[name]
res = evaluate_case(case)
if st.session_state.get("_last_logged") != res["run_id"]:
    record("evaluate_case", mode.value, case_id=case.case_id, run_id=res["run_id"], decision=res["decision"],
           economics_label=res["economics_label"], engine_version=res["engine_version"],
           assumption_version=res["assumption_version"])
    st.session_state["_last_logged"] = res["run_id"]
st.caption(f"{case.description}  \nrun_id `{res['run_id'][:16]}…` · engine {res['engine_version']} · "
           f"assumptions {res['assumption_version']}")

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
            fig.add_bar(y=t["parameter"], x=t["npv_at_low"] - base, base=base, orientation="h", name="low value")
            fig.add_bar(y=t["parameter"], x=t["npv_at_high"] - base, base=base, orientation="h", name="high value")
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

        em = e["emissions"]
        st.markdown("**Emissions ledger** (illustrative CO₂-only)")
        st.dataframe(pd.DataFrame([
            ("Baseline (captured gas flared)", em["baseline_tco2_per_year"]),
            ("Project (reject flared + recovery power)", em["project_tco2_per_year"]),
            ("Net CO₂ avoided", em["net_co2_avoided_t_per_year"]),
        ], columns=["term", "tCO₂/yr"]), hide_index=True, use_container_width=True)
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
    st.caption(f"Solver: {o['solver']}. Each route's standalone economics above carry the shared enabler cost.")

footer()
