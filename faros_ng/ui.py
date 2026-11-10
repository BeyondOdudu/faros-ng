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
from .data.adapters import vnf_deferred

SNAP = Path(__file__).resolve().parent / "data" / "snapshots"
VNF_NOTICE = vnf_deferred.NOTICE
VNF_IN_USE = vnf_deferred.in_use()  # True only once licensed VNF files actually feed the app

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
        "Other data: Copernicus Sentinel-5P TROPOMI methane and ECMWF ERA5 wind (contains modified Copernicus "
        "Sentinel data and Copernicus Climate Change Service information, 2025-2026) through Google Earth "
        "Engine; NOAA ETOPO1 relief (Amante and Eakins 2009); NMDPRA 2026 gas prices from a secondary summary.",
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


@st.cache_data(show_spinner=False)
def load_site_context(manifest_sha: str) -> pd.DataFrame:
    return pd.read_csv(SNAP / "ng_site_context.csv")


EDITABLE_ARCHETYPE = {"capex_musd": "capex", "opex_musd_yr": "opex", "fuel_value_usd_mmbtu": "fuel_value",
                      "capacity_mmscfd": "fgr_capacity", "demand_mmscfd": "demand"}


def archetype_overrides() -> tuple:
    return st.session_state.get("archetype_overrides", ())


def archetype_editor() -> tuple:
    """Editable archetype assumptions. Any edit turns the affected archetype's evidence into `scenario`."""
    from .audit import record
    from .core.priority import archetype_table

    base = archetype_table(())
    shown = archetype_table(archetype_overrides())
    edited = st.data_editor(
        shown, hide_index=True, use_container_width=True, key="archetype_editor_widget",
        disabled=[c for c in shown.columns if c not in EDITABLE_ARCHETYPE],
        column_config={"break_even_mmscfd": st.column_config.NumberColumn("break-even routine flow", format="%.2f")})
    ov = []
    for (_, b), (_, e) in zip(base.iterrows(), edited.iterrows()):
        for col, key in EDITABLE_ARCHETYPE.items():
            if abs(float(e[col]) - float(b[col])) > 1e-12:
                ov.append((b["archetype"], key, float(e[col])))
    ov = tuple(ov)
    if ov != archetype_overrides():
        st.session_state["archetype_overrides"] = ov
        record("archetype_override", current_mode().value, overrides=list(ov))
        st.rerun()
    if st.button("Reset to register defaults", disabled=not ov):
        st.session_state["archetype_overrides"] = ()
        st.session_state.pop("archetype_editor_widget", None)
        st.rerun()
    return ov


@st.cache_data(show_spinner=False)
def load_asset_candidates(manifest_sha: str) -> pd.DataFrame:
    return pd.read_csv(Path(__file__).resolve().parent / "countries" / "ng" / "asset_candidates.csv")
