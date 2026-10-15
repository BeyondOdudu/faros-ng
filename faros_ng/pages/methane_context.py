"""Methane context: planned page (skeleton).

Author: Oduduabasi Uwah (FAROS-NG)
"""
import streamlit as st

from faros_ng.ui import footer, header

header("Methane context")
st.info("This page is in the build plan. Scope:")
st.markdown("""
- Sentinel-5P TROPOMI XCH4 (COPERNICUS/S5P/OFFL/L3_CH4) as regional context only.
- Native footprint about 7 x 5.5 km; the 1.1 km GEE grid is a processing grid, not resolution.
- Never attributes a leak to a facility and never raises attribution confidence.
- Coverage is reported, never interpolated. Spike finding: Dec-Feb 42% onshore / 11% offshore cells with a valid retrieval in 3 months; Jun-Sep about 1% / 0.4%.
- ERA5 10 m wind (ECMWF/ERA5/HOURLY) for upwind/downwind context.
""")
footer()
