"""Model assurance: planned page (skeleton).

Author: Oduduabasi Uwah (FAROS-NG)
"""
import streamlit as st

from faros_ng.ui import footer, header

header("Model assurance")
st.info("This page is in the build plan. Scope:")
st.markdown("""
- Test status for equations, gates, balances, missingness and double-count guards.
- Deliberate failure cases D-02 (safety fail) and D-03 (unknown duty).
- Assumption register and validation and limitations notes.
""")
footer()
