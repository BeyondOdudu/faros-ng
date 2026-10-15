"""Presentation mode: offline walk-through from precomputed synthetic outputs.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import json
from pathlib import Path

import streamlit as st

from faros_ng.ui import footer, header

header("Presentation mode")
FB = Path(__file__).resolve().parents[2] / "presentation_fallback"
index = json.loads((FB / "index.json").read_text())


def load(name: str) -> dict:
    return json.loads((FB / f"{index[name]['slug']}.output.json").read_text())


steps = ["1 · The question", "2 · Same asset, two modes", "3 · Why refusal is the right answer",
         "4 · Synthetic screen", "5 · Where the money is"]
step = st.radio("Step", steps, horizontal=True, label_visibility="collapsed")
st.caption("Runs from presentation_fallback/ with no network. All numbers are from synthetic case D-01, "
           "which is not any real facility.")

pub, syn = load("D-01 (public view)"), load("D-01 (synthetic)")

if step == steps[0]:
    st.markdown("### Which flares are worth recovering, and which claims can we not yet make?")
    st.markdown("Nigeria flared **6.60 bcm in 2025** across 476 satellite-detected sites (World Bank 2026 "
                "tracker). FAROS-NG screens the candidates and then refuses to price any of them until safety, "
                "flare duty and a destination are confirmed.")
elif step == steps[1]:
    a, b = st.columns(2)
    with a:
        st.markdown("#### PUBLIC_SCREENING")
        st.warning(pub["headline"])
        for g in pub["required_confirmations"]:
            st.markdown(f"- **{g['group']}** ({len(g['items'])} items)")
        st.caption(f"run_id {pub['run_id'][:16]}…")
    with b:
        st.markdown("#### SYNTHETIC_DEMONSTRATION")
        st.success(syn["headline"])
        e = syn["per_route"]["fuel_gas_substitution"]["economics"]
        st.metric("Fuel-gas substitution NPV (MUSD)", f"{e['npv_musd']:.1f}")
        st.caption(f"run_id {syn['run_id'][:16]}…")
elif step == steps[2]:
    st.markdown("""
- Satellite volume is **annual and duty-blind**: it cannot separate routine flaring from upset, emergency, purge or pilot flaring.
- World Bank and NOSDRA both use **VIIRS**, so they count as one confirmation, not two.
- TROPOMI methane is regional context. Over the Niger Delta, **under 1 %** of cells have a valid retrieval in the wet season.
- A failed safety gate rejects the case whatever the NPV. Nothing is traded off in a weighted score.
""")
elif step == steps[3]:
    e = syn["per_route"]["fuel_gas_substitution"]
    ec = e["economics"]
    c = st.columns(4)
    c[0].metric("NPV (MUSD)", f"{ec['npv_musd']:.1f}")
    c[1].metric("IRR", f"{ec['irr']:.1%}")
    c[2].metric("Break-even routine flow", f"{ec['break_even_flow_mmscfd']:.2f} MMscfd")
    c[3].metric("Break-even fuel value", f"${ec['break_even_fuel_value_usd_mmbtu']:.2f}/MMBtu")
    st.markdown(f"Label **{ec['label']}**. Low case (P90) NPV {ec['stress']['low']['npv_musd']:.1f} MUSD "
                "(probability not assigned). Largest swing: **" + ec["tornado"][0]["parameter"] + "**.")
    st.markdown("Conditional on: " + "; ".join(e["conditions"]))
else:
    st.markdown("""
1. **Recovered gas to a verified destination**, valued incrementally on an energy basis.
2. **Verification spend only where it changes the decision**: the break-even flow tells the operator how much routine flow must be confirmed before the case holds.
3. **Methane-reporting readiness** (NUPRC Tier 2 from Q3 2026, Tier 3 by January 2027) through an independent screening and reconciliation layer.

Never from penalties or carbon credits.
""")
footer()
