"""FAROS-NG entry point. Run: streamlit run streamlit_app.py

Author: Oduduabasi Uwah (FAROS-NG)
"""
import streamlit as st

from faros_ng.ui import mode_selector

st.set_page_config(page_title="FAROS-NG", page_icon=":material/local_fire_department:", layout="wide")

P = "faros_ng/pages/"
pages = {
    "Screen": [
        st.Page(P + "national_screening.py", title="National screening", icon=":material/map:", default=True),
        st.Page(P + "methane_context.py", title="Methane context", icon=":material/cloud:"),
        st.Page(P + "site_assessment.py", title="Site assessment", icon=":material/fact_check:"),
    ],
    "Decide": [
        st.Page(P + "recovery_scenario_lab.py", title="Recovery scenario lab", icon=":material/science:"),
        st.Page(P + "reporting_reconciliation.py", title="Reporting reconciliation", icon=":material/balance:"),
        st.Page(P + "action_audit_log.py", title="Action and audit log", icon=":material/history:"),
    ],
    "Assure and present": [
        st.Page(P + "model_assurance.py", title="Model assurance", icon=":material/verified:"),
        st.Page(P + "presentation_mode.py", title="Presentation mode", icon=":material/slideshow:"),
        st.Page(P + "faros_product.py", title="FAROS as a product", icon=":material/storefront:"),
    ],
}

st.sidebar.markdown("### FAROS-NG")
st.sidebar.caption("Flare Analytics and Recovery Opportunity Screening, Nigeria")
mode_selector()
st.navigation(pages).run()
