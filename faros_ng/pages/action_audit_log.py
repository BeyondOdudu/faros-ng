"""Action and audit log: planned page (skeleton).

Author: Oduduabasi Uwah (FAROS-NG)
"""
import streamlit as st

from faros_ng.ui import footer, header

header("Action and audit log")
st.info("This page is in the build plan. Scope:")
st.markdown("""
- Every evaluation recorded with run_id, mode, inputs hash, engine and assumption version.
- User actions (mode switches, overrides, exports) logged; nothing silently crosses modes.
""")
footer()
