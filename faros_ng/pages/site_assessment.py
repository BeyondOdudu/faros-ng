"""Site assessment: planned page (skeleton).

Author: Oduduabasi Uwah (FAROS-NG)
"""
import streamlit as st

from faros_ng.ui import footer, header

header("Site assessment")
st.info("This page is in the build plan. Scope:")
st.markdown("""
- Claim-specific confidence (0-3) per claim: flare exists, persistent, volume order, duty, attribution.
- Lineage panel: World Bank and NOSDRA share VIIRS lineage and never count as two confirmations.
- Indicative attribution with geodesic distance and alternatives; never auto-picks the nearest asset.
- Verification pack: the minimum confirmations that would change the decision.
""")
footer()
