"""Methane context: TROPOMI XCH4 coverage and regional levels, ERA5 wind. Context only.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from faros_ng.data.adapters import tropomi_gee as t
from faros_ng.ui import footer, header

header("Methane context")
st.error("Regional context only. TROPOMI never attributes a leak to a facility and never raises attribution "
         "confidence. Native footprint is about 7 × 5.5 km; the 1.1 km Earth Engine grid is a processing grid, "
         "not resolution. Coverage is reported, never interpolated.", icon=":material/block:")

st.subheader("Seasonal coverage over the Niger Delta (precomputed)")
snap = t.load_snapshot()
if snap:
    rows = []
    for r in snap:
        for zone in ("onshore", "offshore"):
            rows.append({"window": r["label"], "zone": zone,
                         "cells with ≥1 valid retrieval": r[zone]["cell_fraction_with_retrieval"] or 0.0})
    df = pd.DataFrame(rows)
    st.plotly_chart(px.bar(df, x="window", y="cells with ≥1 valid retrieval", color="zone", barmode="group",
                           height=320, range_y=(0, 1)).update_yaxes(tickformat=".0%"), use_container_width=True)
    st.dataframe(pd.DataFrame([{"window": r["label"], "granules": r["granules"],
                                "XCH4 p10/p50/p90 (ppb)": " / ".join("n/a" if x is None else f"{x:.0f}"
                                                                      for x in r["xch4_ppb_p10_p50_p90"]),
                                "ERA5 mean u10, v10 (m/s)": ", ".join("n/a" if x is None else f"{x:.1f}"
                                                                      for x in r["era5_mean_u10_v10"])}
                               for r in snap]), hide_index=True, use_container_width=True)
    st.caption("Cloud cover in the wet season removes almost all valid retrievals. Methane context is therefore "
               "offered for dry-season windows only, and offshore coverage stays sparse all year.")
else:
    st.info("Coverage snapshot not_available. Run `python -m scripts.build_tropomi_snapshot`.")


@st.cache_data(show_spinner="Querying Earth Engine…", ttl=24 * 3600)
def live(start: str, end: str) -> tuple[dict, str]:
    return t.coverage_summary(start, end), t.mean_xch4_thumb(start, end)


st.subheader("Live window (Earth Engine)")
c1, c2 = st.columns(2)
end = c2.date_input("End", value=date(2026, 3, 1))
start = c1.date_input("Start", value=end - timedelta(days=90))
if st.button("Query Earth Engine"):
    try:
        summary, url = live(str(start), str(end))
        k = st.columns(3)
        k[0].metric("Onshore cells with retrieval", f"{(summary['onshore']['cell_fraction_with_retrieval'] or 0):.0%}")
        k[1].metric("Offshore cells with retrieval",
                    f"{(summary['offshore']['cell_fraction_with_retrieval'] or 0):.0%}")
        k[2].metric("Granules", summary["granules"])
        st.image(url, caption=f"Mean XCH4 {start} to {end} (1850-1980 ppb, blue→red). Land in grey. Blank = no "
                              "valid retrieval: not zero, not interpolated.")
    except Exception as exc:  # GEE unavailable offline: say so, don't fake it
        st.warning(f"Earth Engine not_available ({exc.__class__.__name__}). Showing precomputed context only.")
footer()
