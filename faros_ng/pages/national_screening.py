"""National screening: World Bank 2026 site estimates, coverage-aware persistence, indicative labels.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import os

import plotly.express as px
import streamlit as st

from faros_ng.audit import record
from faros_ng.core.evidence import OperatingMode
from faros_ng.core.export import export_screening_csv, export_screening_markdown
from faros_ng.core.persistence import LOW_COVERAGE, annual_persistence
from faros_ng.core.priority import NOTE as PRIORITY_NOTE
from faros_ng.core.priority import (COST_SENSITIVE, LEVELS, archetype_capex_threshold, archetype_params,
                                    evidence_for, portfolio)
from faros_ng.data.adapters.worldbank import complete_site_years
from faros_ng.ui import (archetype_editor, archetype_overrides, footer, header, load_site_context,
                         load_wb_attribution, load_wb_observations, wb_manifest)

OFFLINE_DEFAULT = os.environ.get("FAROS_OFFLINE") == "1"
PRIORITY_COLOURS = {"high": "#b2182b", "medium": "#ef8a62", "cost_sensitive": "#7b3294", "low": "#67a9cf",
                    "not_assessed": "#bdbdbd"}
PRIORITY_LABELS = {"high": "High priority", "medium": "Medium priority", "cost_sensitive": "Cost-sensitive", "low": "Low priority", "not_assessed": "Not assessed"}

mode = header("National screening")

if mode == OperatingMode.SYNTHETIC_DEMONSTRATION:
    st.info("Public flare intelligence is shown read-only in every mode. Synthetic values never overwrite it.")

man = wb_manifest()
sha = man["raw"]["sha256"]
obs = load_wb_observations(sha)
att = load_wb_attribution(sha)

years = sorted(obs["year"].unique())
c1, c2, c3 = st.columns([2, 2, 3])
year = c1.select_slider("Year", options=years, value=years[-1])
loc = c2.multiselect("Location", ["onshore", "offshore"], default=["onshore", "offshore"])
window = c3.slider("Persistence window (years, ending at selected year)", 3, len(years), 5)

full = complete_site_years(obs, range(years[0], years[-1] + 1))
pers = annual_persistence(full[full["year"] <= year], range(year - window + 1, year + 1))
yr = obs[(obs["year"] == year) & (obs["location"].isin(loc))].merge(pers, on="flare_site_id", how="left")
yr = yr.merge(att[["flare_site_id", "candidate_asset", "candidate_operator"]], on="flare_site_id", how="left")
yr["status"] = yr["low_coverage"].map({True: "low coverage (greyed)", False: "adequate coverage"})

nondet = int((yr["missing"] == "not_detected_during_valid_observation").sum())
yr = yr[yr["value"].notna()]
k1, k2, k3, k4 = st.columns(4)
k1.metric(f"Sites detected in {year}", f"{len(yr):,}", help=f"{nondet} catalogued sites had no detection "
          "(not_detected_during_valid_observation, not zero flow)")
k2.metric(f"{year} volume (bcm)", f"{yr['value'].sum() / 1000:.2f}")
k3.metric("Offshore share", f"{yr.loc[yr.location == 'offshore', 'value'].sum() / max(yr['value'].sum(), 1e-9):.0%}")
k4.metric("Evidence class", "retrieved")

ov = archetype_overrides()
ctx = load_site_context(sha)
prio = portfolio(obs[obs["year"] == year], pers, ctx, ov)
yr = yr.merge(prio[["flare_site_id", "asset_context_inferred", "label_depth_conflict", "archetype",
                    "required_routine_fraction", "priority", "reason"]], on="flare_site_id", how="left")

mc1, mc2 = st.columns([3, 2])
colour_by = mc1.radio("Colour sites by", ["Annual persistence", "Verification priority"], horizontal=True)
offline = mc2.toggle("Offline basemap (no map tiles)", value=OFFLINE_DEFAULT,
                     help="Use when there is no internet: sites still plot, without the background map.")
map_style = "white-bg" if offline else "carto-positron"
yr["size"] = yr["value"].clip(lower=1)
hover = {"value": ":.1f", "location": True, "asset_context_inferred": True, "persistence": ":.2f",
         "coverage": ":.2f", "priority": True, "candidate_asset": True, "candidate_operator": True,
         "size": False, "lat": ":.3f", "lon": ":.3f"}
if colour_by == "Annual persistence":
    fig = px.scatter_map(yr, lat="lat", lon="lon", size="size", size_max=28, zoom=6.2, height=560,
                         color="persistence", color_continuous_scale="YlOrRd", range_color=(0, 1),
                         hover_name="flare_site_id", hover_data=hover, map_style=map_style)
    fig.update_layout(coloraxis_colorbar_title="Annual<br>persistence")
else:
    fig = px.scatter_map(yr, lat="lat", lon="lon", size="size", size_max=28, zoom=6.2, height=560,
                         color="priority", color_discrete_map=PRIORITY_COLOURS,
                         category_orders={"priority": list(PRIORITY_COLOURS)},
                         hover_name="flare_site_id", hover_data=hover, map_style=map_style)
low = yr[yr["low_coverage"]]
if len(low):
    fig.add_scattermap(lat=low["lat"], lon=low["lon"], mode="markers", marker={"color": "#9e9e9e", "size": 9},
                       name="low coverage", hovertext=low["flare_site_id"])
fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
st.plotly_chart(fig, use_container_width=True)
st.caption(
    f"Bubble size: {year} flare volume (million m³, retrieved). Persistence: share of valid annual estimates with "
    f"a detection in the {window}-year window. Sites with coverage below {LOW_COVERAGE:.0%} are greyed. "
    "Persistence here is annual; nightly persistence cannot be derived from annual estimates. "
    "Labels (field, operator) are the tracker's indicative source labels, versioned separately; proximity is "
    "not attribution.")

st.subheader("Verification priority")
st.info(PRIORITY_NOTE, icon=":material/rule:")
pv = yr.groupby("priority", as_index=False).agg(sites=("flare_site_id", "size"), volume=("value", "sum"))
pm = st.columns(5)
for col, level in zip(pm, LEVELS):
    row = pv[pv["priority"] == level]
    n = int(row["sites"].iloc[0]) if len(row) else 0
    v = float(row["volume"].iloc[0]) if len(row) else 0.0
    col.metric(PRIORITY_LABELS[level], f"{n} sites", f"{v:,.0f} million m³ in {year}", delta_color="off")
cs = yr[yr["priority"] == COST_SENSITIVE]
for c, g in cs.groupby("asset_context_inferred"):
    aid = g["archetype"].iloc[0]
    st.warning(f"**{len(g)} {c.replace('_', ' ')} sites ({g['value'].sum():,.0f} million m³) are cost-sensitive.** No "
               f"generic package breaks even at its assumed cost, but {aid} would if its all-in capex were at most "
               f"{archetype_capex_threshold(aid, ov):.1f} MUSD (assumed {archetype_params(aid, ov)['capex']:.1f}). "
               "For these sites, a cost estimate is worth more than a flare-duty survey.", icon=":material/warning:")
st.caption(f"High: break-even if at most half of the observed flaring is confirmed routine. Medium: only if more "
           f"than half is. Cost-sensitive: no package breaks even at assumed cost, but one would at a capex within "
           f"30 % below it. Low: intermittent, too small, or no package close to break-even. Evidence "
           f"class: **{evidence_for(ov)}** (generic archetype costs). Asset context is inferred from the World Bank "
           f"label and ETOPO1 depth (> 200 m = deepwater); {int(ctx['label_depth_conflict'].sum())} offshore-labelled "
           "sites sit at or above sea level on the 1.8 km grid and are flagged.")
st.caption("High priority is a shortlist of where to verify first, not recoverable gas. At the register defaults, "
           "most high-priority sites are onshore and qualify through the small CNG archetype (G-04). Its gas "
           f"value, currently USD {archetype_params('ON-CNG-S', ov)['fuel_value']:.1f}/MMBtu, is a scenario "
           "assumption with no quoted "
           "source, and the high-priority count is sensitive to it: lower it in the editor below to see the "
           "ranking move.")
with st.expander("Archetype assumptions (edit to test sensitivity)"):
    archetype_editor()
    st.caption("Defaults are register values G-01 to G-04 (assumed). Any edit makes the priority evidence "
               "`scenario` and is written to the audit log.")

st.subheader("Screening candidates")
st.caption("Ordered by volume only to make the list readable; this is not a recommendation.")
cols = ["flare_site_id", "location", "asset_context_inferred", "value", "persistence", "coverage", "priority",
        "required_routine_fraction", "candidate_asset", "candidate_operator"]
st.dataframe(yr.sort_values("value", ascending=False)[cols].rename(columns={"value": f"{year} volume (million m³)"}),
             hide_index=True, use_container_width=True,
             column_config={"required_routine_fraction": st.column_config.NumberColumn(
                 "routine share needed for break-even", format="%.2f"),
                 "persistence": st.column_config.NumberColumn(format="%.2f"),
                 "coverage": st.column_config.NumberColumn(format="%.2f")})
export_table = yr.sort_values("value", ascending=False)[cols]
x1, x2, _ = st.columns([1, 1, 2])
x1.download_button("Candidates .csv", export_screening_csv(export_table, year, mode.value, window, evidence_for(ov)),
                   file_name=f"faros_screening_{year}_{mode.value.lower()}.csv", mime="text/csv",
                   icon=":material/download:", use_container_width=True,
                   on_click=record, args=("export_screening_csv", mode.value), kwargs={"year": year})
x2.download_button("Summary .md", export_screening_markdown(export_table, year, mode.value, window, evidence_for(ov),
                                                            "value"),
                   file_name=f"faros_screening_{year}_{mode.value.lower()}.md", icon=":material/download:",
                   use_container_width=True,
                   on_click=record, args=("export_screening_md", mode.value), kwargs={"year": year})

st.subheader("National trend")
trend = obs.groupby(["year", "location"], as_index=False)["value"].sum()
trend["bcm"] = trend["value"] / 1000
st.plotly_chart(px.bar(trend, x="year", y="bcm", color="location", height=320,
                       labels={"bcm": "Flare volume (bcm)"}), use_container_width=True)

with st.expander("Dataset lineage"):
    st.json(man)
    st.markdown("World Bank and NOSDRA tracker values both derive from VIIRS (lineage group `VIIRS`), "
                "so they are never counted as two independent confirmations.")
footer()
