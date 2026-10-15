"""Shared Streamlit chrome: banner, mode selector, footer, data loaders.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from .core.evidence import MODE_LABELS, OperatingMode
from .core.schemas import BANNER, ENGINE_VERSION, SUBTITLE

SNAP = Path(__file__).resolve().parent / "data" / "snapshots"
VNF_NOTICE = ("This product was made utilizing VIIRS Nightfire (VNF) nightly data produced by the Earth "
              "Observation Group, Payne Institute for Public Policy, Colorado School of Mines.")
VNF_IN_USE = False  # set True only once licensed VNF data actually feeds a page

MODE_COLOURS = {
    OperatingMode.PUBLIC_SCREENING: "#1f6f8b",
    OperatingMode.SANITIZED_OPERATOR_REVIEW: "#7a5c00",
    OperatingMode.SYNTHETIC_DEMONSTRATION: "#8b1f5c",
}


def current_mode() -> OperatingMode:
    return OperatingMode(st.session_state.get("mode", OperatingMode.PUBLIC_SCREENING.value))


def mode_selector() -> OperatingMode:
    from .audit import record

    options = [m.value for m in OperatingMode]
    if "mode" not in st.session_state:
        st.session_state["mode"] = options[0]
    st.sidebar.selectbox("Operating mode", options, key="mode",
                         format_func=lambda v: v.replace("_", " ").title(),
                         on_change=lambda: record("mode_switch", st.session_state["mode"]))
    return current_mode()


def header(title: str) -> OperatingMode:
    mode = current_mode()
    st.warning(BANNER, icon=":material/info:")
    c = MODE_COLOURS[mode]
    st.markdown(
        f"<div style='border-left:6px solid {c};padding:4px 10px;margin-bottom:8px'>"
        f"<b>Mode: {mode.value}</b> &middot; {MODE_LABELS[mode]}</div>", unsafe_allow_html=True)
    st.title(title)
    return mode


def footer() -> None:
    st.divider()
    lines = [
        f"FAROS-NG v{ENGINE_VERSION} &middot; {SUBTITLE} &middot; Built by Oduduabasi Uwah.",
        "Flare data: World Bank Global Gas Flaring Tracker, 23 June 2026 release (site-level 2012-2025), "
        "GFMR / Payne Institute EOG.",
        BANNER,
    ]
    if VNF_IN_USE:
        lines.insert(1, VNF_NOTICE)
    st.caption("  \n".join(lines), unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load_wb_observations(manifest_sha: str) -> pd.DataFrame:
    return pd.read_csv(SNAP / "ng_worldbank_2026_observations.csv")


@st.cache_data(show_spinner=False)
def load_wb_attribution(manifest_sha: str) -> pd.DataFrame:
    return pd.read_csv(SNAP / "ng_worldbank_2026_attribution.csv")


def wb_manifest() -> dict:
    return json.loads((SNAP / "ng_worldbank_2026_manifest.json").read_text())
