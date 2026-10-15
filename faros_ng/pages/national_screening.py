"""National screening: World Bank 2026 site estimates, coverage-aware persistence, indicative labels.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import plotly.express as px
import streamlit as st

from faros_ng.core.evidence import OperatingMode
from faros_ng.core.persistence import LOW_COVERAGE, annual_persistence
from faros_ng.data.adapters.worldbank import complete_site_years
from faros_ng.ui import footer, header, load_wb_attribution, load_wb_observations, wb_manifest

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

yr["size"] = yr["value"].clip(lower=1)
fig = px.scatter_map(
    yr, lat="lat", lon="lon", size="size", size_max=28, zoom=6.2, height=560,
    color="persistence", color_continuous_scale="YlOrRd", range_color=(0, 1),
    hover_name="flare_site_id",
    hover_data={"value": ":.1f", "location": True, "persistence": ":.2f", "coverage": ":.2f",
                "candidate_asset": True, "candidate_operator": True, "size": False, "lat": ":.3f", "lon": ":.3f"},
    map_style="carto-positron",
)
low = yr[yr["low_coverage"]]
if len(low):
    fig.add_scattermap(lat=low["lat"], lon=low["lon"], mode="markers", marker={"color": "#9e9e9e", "size": 9},
                       name="low coverage", hovertext=low["flare_site_id"])
fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), coloraxis_colorbar_title="Annual<br>persistence")
st.plotly_chart(fig, use_container_width=True)
st.caption(
    f"Bubble size: {year} flare volume (million m³, retrieved). Colour: share of valid annual estimates with a "
    f"detection in the {window}-year window. Sites with coverage below {LOW_COVERAGE:.0%} are greyed. "
    "Persistence here is annual; nightly persistence cannot be derived from annual estimates. "
    "Labels (field, operator) are the tracker's indicative source labels, versioned separately; proximity is "
    "not attribution.")

st.subheader("Screening candidates")
st.caption("Ranked by volume only to order the list; this is not a recommendation.")
cols = ["flare_site_id", "location", "value", "persistence", "coverage", "candidate_asset", "candidate_operator"]
st.dataframe(yr.sort_values("value", ascending=False)[cols].rename(columns={"value": f"{year} volume (million m³)"}),
             hide_index=True, use_container_width=True)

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
