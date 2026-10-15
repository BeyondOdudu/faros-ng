"""Reporting reconciliation: operator-reported flare volumes vs public satellite estimates (NUPRC readiness).

Author: Oduduabasi Uwah (FAROS-NG)
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from faros_ng.audit import record
from faros_ng.cases import synthetic_reconciliation
from faros_ng.core import reconcile as R
from faros_ng.core.evidence import OperatingMode
from faros_ng.core.export import export_reconciliation_markdown
from faros_ng.countries.ng import regulations
from faros_ng.ui import footer, header, load_wb_attribution, load_wb_observations, wb_manifest

mode = header("Reporting reconciliation")
st.markdown("An independent check between what is **reported** and what satellites **see**. FAROS does not decide "
            "which number is right. It shows where the two disagree, so that measurement-based (Tier 2/3) effort "
            "goes there first.")

with st.expander("Regulatory context (dated, not modelled)"):
    st.dataframe(pd.DataFrame(regulations.CONTEXT), hide_index=True, use_container_width=True,
                 column_config={"source": st.column_config.LinkColumn()})
    st.caption(regulations.NOTE)

sha = wb_manifest()["raw"]["sha256"]
obs = load_wb_observations(sha)

if mode == OperatingMode.PUBLIC_SCREENING:
    st.subheader("Public baseline for a reconciliation")
    st.info("Public mode has no reported volumes. Below is the satellite side an operator would reconcile "
            "against. Switch to Sanitized Operator Review to upload reported volumes.")
    att = load_wb_attribution(sha)
    labels = (obs.merge(att[["flare_site_id", "candidate_asset"]], on="flare_site_id")
              .groupby("candidate_asset")["value"].sum().sort_values(ascending=False))
    pick = st.multiselect("Indicative field labels (World Bank source labels; not attribution)", labels.index,
                          default=list(labels.index[:3]))
    sites = att[att["candidate_asset"].isin(pick)]["flare_site_id"]
    d = obs[obs["flare_site_id"].isin(sites)]
    base = d.groupby("year").agg(satellite_mm3=("value", "sum"), sites=("flare_site_id", "nunique"),
                                 not_detected=("value", lambda s: int(s.isna().sum()))).reset_index()
    st.dataframe(base, hide_index=True, use_container_width=True,
                 column_config={"satellite_mm3": st.column_config.NumberColumn("satellite (million m³)",
                                                                               format="%.1f")})
    st.caption("Sum of retrieved site estimates; non-detections are counted, not treated as zero flow.")
    footer()
    st.stop()

# --- Reported side: synthetic demo or sanitized upload ---------------------------------------------------
if mode == OperatingMode.SYNTHETIC_DEMONSTRATION:
    reported, sat_obs = synthetic_reconciliation()
    st.caption("Synthetic reporting units paired with synthetic satellite values. No real site is used.")
else:
    sat_obs = obs
    c1, c2 = st.columns(2)
    c1.download_button("Download reporting template (CSV)", R.template_csv(), file_name="faros_reported_volumes.csv",
                       mime="text/csv")
    up = c2.file_uploader("Reported volumes (CSV, de-identified units)", type=["csv"])
    if up is None and "reported_volumes" not in st.session_state:
        st.info("Upload reported annual flare volumes per reporting unit, each linked to public flare site IDs "
                "(e.g. `wb2026:s_3861`). The file stays in this browser session only.")
        footer()
        st.stop()
    if up is not None:
        parsed, issues = R.parse_reported(up.getvalue().decode("utf-8"), set(obs["flare_site_id"]))
        if issues:
            st.error("Refused:\n\n" + "\n".join(f"- {i}" for i in issues))
            record("reconciliation_upload_refused", mode.value, n_issues=len(issues))
            footer()
            st.stop()
        st.session_state["reported_volumes"] = parsed
    reported = st.session_state["reported_volumes"]

tol = st.slider("Screening tolerance (±)", 0.10, 0.60, R.DEFAULT_TOLERANCE, 0.05,
                help="Assumed (register R-01). The World Bank does not publish site-level uncertainty.")
tol_ev = "assumed" if abs(tol - R.DEFAULT_TOLERANCE) < 1e-9 else "scenario"
rec = R.reconcile(reported, sat_obs, tol)
summ = R.summary(rec)

m = st.columns(4)
m[0].metric("Unit-years", summ["unit_years"])
m[1].metric("Within tolerance", summ["status_counts"].get(R.CONSISTENT, 0))
m[2].metric("Need measurement attention",
            sum(summ["status_counts"].get(s, 0) for s in (R.BELOW, R.ABOVE, R.SAT_NOT_DETECTED, R.NOT_REPORTED)))
m[3].metric("Reported / satellite (paired)", "n/a" if summ["paired_ratio"] is None else f"{summ['paired_ratio']:.2f}")

both = rec.dropna(subset=["reported_mm3", "satellite_mm3"])
if len(both):
    mx = float(max(both["reported_mm3"].max(), both["satellite_mm3"].max())) * 1.1
    fig = go.Figure()
    fig.add_scatter(x=[0, mx], y=[0, mx], mode="lines", line=dict(color="black"), name="reported = satellite")
    fig.add_scatter(x=[0, mx], y=[0, mx * (1 + tol)], mode="lines", line=dict(dash="dot", color="grey"),
                    name=f"+{tol:.0%}")
    fig.add_scatter(x=[0, mx], y=[0, mx * (1 - tol)], mode="lines", line=dict(dash="dot", color="grey"),
                    name=f"-{tol:.0%}")
    for status, g in both.groupby("status"):
        fig.add_scatter(x=g["satellite_mm3"], y=g["reported_mm3"], mode="markers", name=status,
                        text=g["unit_id"] + " " + g["year"].astype(str), marker=dict(size=11))
    fig.update_layout(height=380, xaxis_title="Satellite estimate (million m³/yr)",
                      yaxis_title="Reported (million m³/yr)", margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig, use_container_width=True)

st.dataframe(rec, hide_index=True, use_container_width=True,
             column_config={c: st.column_config.NumberColumn(format="%.2f")
                            for c in ("reported_mm3", "satellite_mm3", "ratio_reported_to_satellite")})
st.caption("Where both sides exist, the volume claim has two independent lineages (operator and VIIRS). "
           f"Tolerance evidence class: {tol_ev}. Satellite values are read-only and never overwritten.")

st.download_button("Reconciliation note (.md)", export_reconciliation_markdown(rec, summ, mode.value, tol, tol_ev),
                   file_name=f"faros_reconciliation_{mode.value.lower()}.md", icon=":material/download:",
                   on_click=record, args=("export_reconciliation", mode.value))
footer()
