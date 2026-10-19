"""Site assessment: claim-specific confidence, lineage panel and verification pack.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import pandas as pd
import plotly.express as px
import streamlit as st

from faros_ng.core.attribution import ATTRIBUTION_VERSION, DEFAULT_MAX_KM, candidates
from faros_ng.core.confidence import assess_site, independent_lineages, mm3_per_year_to_mmscfd
from faros_ng.core.persistence import annual_persistence
from faros_ng.core.priority import NOTE as PRIORITY_NOTE
from faros_ng.core.priority import archetype_table, evidence_for, site_priority
from faros_ng.data.adapters import nosdra, vnf_deferred
from faros_ng.data.adapters.worldbank import complete_site_years
from faros_ng.ui import (archetype_overrides, footer, header, load_asset_candidates, load_site_context,
                         load_wb_attribution, load_wb_observations, wb_manifest)

header("Site assessment")

sha = wb_manifest()["raw"]["sha256"]
obs = load_wb_observations(sha)
att = load_wb_attribution(sha).set_index("flare_site_id")
last = int(obs["year"].max())

latest = obs[obs["year"] == last].sort_values("value", ascending=False)
choices = latest["flare_site_id"].tolist()
li = latest.set_index("flare_site_id")


def _fmt(s: str) -> str:
    val = li.loc[s, "value"]
    vol = "not detected" if pd.isna(val) else f"{val:.1f} million m³"
    return f"{s} · {li.loc[s, 'location']} · {vol} ({last})"


site = st.selectbox("Flare site (ordered by latest volume)", choices, format_func=_fmt)

hist = obs[obs["flare_site_id"] == site].sort_values("year")
full = complete_site_years(hist, range(int(obs["year"].min()), last + 1))
p = annual_persistence(full, range(last - 4, last + 1)).iloc[0]
lab = att.loc[site] if site in att.index else None
v_last = hist.loc[hist["year"] == last, "value"]
v = float(v_last.iloc[0]) if len(v_last) and pd.notna(v_last.iloc[0]) else None
v_status = None if v is not None else (hist.loc[hist["year"] == last, "missing"].iloc[0] if len(v_last)
                                       else "not_observed")

sources = [
    {"source": "World Bank GGFT 2026 site estimate", "lineage_group": "VIIRS", "available": True, "status": "in use"},
    {"source": "NOSDRA Gas Flare Tracker", "lineage_group": nosdra.LINEAGE_GROUP, "available": False,
     "status": f"{nosdra.LAST_STATUS} (checked {nosdra.LAST_CHECKED})"},
    {"source": "VIIRS Nightfire nightly (EOG)", "lineage_group": vnf_deferred.LINEAGE_GROUP,
     "available": vnf_deferred.in_use(),
     "status": "in use" if vnf_deferred.in_use() else "deferred (licence pending)"},
    {"source": "Sentinel-5P TROPOMI CH4", "lineage_group": "TROPOMI (context only)", "available": False,
     "status": "regional context; never counts toward attribution"},
    {"source": "Operator records", "lineage_group": "operator", "available": False, "status": "not in public mode"},
]
lineages = independent_lineages([s for s in sources if s["lineage_group"] != "TROPOMI (context only)"])

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"{last} volume", str(v_status).replace("_", " ") if v is None else f"{v:.1f} million m³")
c2.metric("≈ average rate", "not_calculated" if v is None else f"{mm3_per_year_to_mmscfd(v):.2f} MMscfd")
c3.metric("5-yr annual persistence", "not_calculated" if pd.isna(p["persistence"]) else f"{p['persistence']:.0%}")
c4.metric("Independent lineages", lineages)
st.caption("The average rate is the annual volume spread evenly over the year (derived). It is not a routine-flow "
           "basis: duty split is unknown in public mode.")

st.plotly_chart(px.bar(hist, x="year", y="value", height=260,
                       labels={"value": "Flare volume (million m³/yr)"}), use_container_width=True)

st.subheader("Claim-specific confidence (0-3)")
claims = assess_site(v, None if pd.isna(p["persistence"]) else float(p["persistence"]), float(p["coverage"]),
                     lab is not None and isinstance(lab.get("candidate_asset"), str), lineages)
st.dataframe(pd.DataFrame([c.__dict__ for c in claims]).rename(columns={"to_raise": "what would raise it"}),
             hide_index=True, use_container_width=True)
st.caption("0 no support · 1 indicative · 2 supported by one lineage · 3 independently confirmed. "
           "One lineage can never reach 3.")

st.subheader("Lineage panel")
st.dataframe(pd.DataFrame(sources), hide_index=True, use_container_width=True)
st.caption("World Bank, NOSDRA and VNF all derive from VIIRS: together they count as one confirmation.")

st.subheader("Indicative attribution")
src_label = lab.get("candidate_asset") if lab is not None and isinstance(lab.get("candidate_asset"), str) else None
if lab is not None:
    st.markdown(f"Source label: **{src_label or 'not_available'}** · operator label "
                f"**{lab.get('candidate_operator') if isinstance(lab.get('candidate_operator'), str) else 'not_available'}**"
                f" · version `{lab['attribution_version']}` · evidence *inferred*.")
srow = hist.iloc[0]
alts = candidates(float(srow["lat"]), float(srow["lon"]), load_asset_candidates(sha), source_label=src_label,
                  exclude_site_id=site)
st.markdown(f"**Alternatives by distance** (version `{ATTRIBUTION_VERSION}`: labels of neighbouring flare sites within "
            f"{DEFAULT_MAX_KM:.0f} km, geodesic):")
ac = load_asset_candidates(sha)
label_elsewhere = bool(src_label) and ((ac["asset"] == src_label) & (ac["flare_site_id"] != site)).any()
if alts.empty:
    st.info(f"No labelled flare lies within {DEFAULT_MAX_KM:.0f} km (not_available). Attribution stays unknown.")
else:
    st.dataframe(alts, hide_index=True, use_container_width=True,
                 column_config={"distance_km": st.column_config.NumberColumn(format="%.1f")})
if src_label and not label_elsewhere:
    st.info("No other flare carries this source label, so proximity neither supports nor contradicts it.")
elif src_label and (alts.empty or not alts["matches_source_label"].any()):
    st.warning("Nearby flares carry other labels and none nearby carries this one. Treat attribution as "
               "unresolved.")
elif src_label and len(alts) > 1:
    st.caption("Other labels also sit nearby: attribution remains indicative.")
st.caption("Labels are indicative and versioned separately from observations. Alternatives are listed by distance "
           "only: proximity is not attribution, and no candidate is ever selected automatically. Only an operator "
           "confirmation (sanitized review) can resolve attribution.")

st.subheader("Verification priority")
ov = archetype_overrides()
ctx_all = load_site_context(sha)
crow = ctx_all[ctx_all["flare_site_id"] == site]
context = crow["asset_context_inferred"].iloc[0] if len(crow) else "unknown"
sp = site_priority(v, None if pd.isna(p["persistence"]) else float(p["persistence"]), float(p["coverage"]),
                   context, ov)
depth = crow["etopo1_elevation_m"].iloc[0] if len(crow) else None
conflict = bool(crow["label_depth_conflict"].iloc[0]) if len(crow) else False
st.markdown(f"Inferred asset context: **{context}** (World Bank label + ETOPO1 "
            f"{'elevation' if depth is not None and depth >= 0 else 'depth'} "
            f"{'n/a' if depth is None else f'{abs(depth):.0f} m'}; evidence *inferred*)"
            + (" ⚠️ label/depth conflict on the 1.8 km grid" if conflict else ""))
lvl = sp["priority"]
(st.error if lvl == "high" else st.warning if lvl in ("medium", "cost_sensitive") else st.info)(
    f"**{lvl.replace('_', ' ').title()} verification priority**: {sp['reason']}.")
arch = archetype_table(ov)
arch = arch[arch["context"] == context].copy()
if v is not None and len(arch):
    rate = mm3_per_year_to_mmscfd(v)
    arch["routine share needed"] = arch["break_even_mmscfd"].map(lambda b: None if pd.isna(b) else b / rate)
st.dataframe(arch, hide_index=True, use_container_width=True,
             column_config={"break_even_mmscfd": st.column_config.NumberColumn(format="%.2f"),
                            "capex_threshold_musd": st.column_config.NumberColumn("break-even capex (MUSD)",
                                                                                  format="%.1f"),
                            "routine share needed": st.column_config.NumberColumn(format="%.2f")})
st.caption(PRIORITY_NOTE + f" Evidence class: {evidence_for(ov)}. Archetype assumptions are editable on the "
           "National screening page.")

st.subheader("Verification pack")
st.markdown("""
The minimum confirmations that would change the screening decision for this site:

1. **Flare-duty split**: routine vs maintenance, upset, emergency, purge and pilot. Only routine flow is eligible.
2. **Routine flow basis**: metered or reconciled routine flow, replacing the satellite annual average.
3. **Safety design**: safe bypass to flare kept, relief capacity unaffected, purge and pilot kept, oxygen
   ingress controlled.
4. **Destination**: an available offtake (fuel-gas demand, export capacity or reservoir acceptance).

Until these are confirmed, public mode returns *economics blocked*. That is the intended result.
""")
footer()
