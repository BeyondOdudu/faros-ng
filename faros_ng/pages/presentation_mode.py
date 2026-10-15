"""Presentation mode: planned page (skeleton).

Author: Oduduabasi Uwah (FAROS-NG)
"""
import streamlit as st

from faros_ng.ui import footer, header

header("Presentation mode")
st.info("This page is in the build plan. Scope:")
st.markdown("""
- Offline walk-through of synthetic D-01 from precomputed outputs in presentation_fallback/.
- Shows the public-mode refusal and the synthetic-mode screen side by side.
""")
footer()
