"""Action and audit log: every evaluation with run_id, mode and versions.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import pandas as pd
import streamlit as st

from faros_ng.audit import LOG, read
from faros_ng.ui import footer, header

header("Action and audit log")
rows = read()
if not rows:
    st.info("No actions recorded yet (not_observed). Evaluations in the scenario lab are logged here.")
else:
    df = pd.DataFrame(rows).iloc[::-1]
    modes = st.multiselect("Mode", sorted(df["mode"].unique()), default=sorted(df["mode"].unique()))
    st.dataframe(df[df["mode"].isin(modes)], hide_index=True, use_container_width=True)
    st.download_button("Download log (JSON lines)", LOG.read_bytes(), file_name="faros_audit_log.jsonl")
st.caption("Append-only and local to this machine. Each entry carries the run_id (SHA-256 of datasets, inputs, "
           "assumption version and engine version), so any result can be reproduced.")
footer()
