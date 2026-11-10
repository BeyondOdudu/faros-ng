"""Presentation mode: offline walk-through from precomputed synthetic outputs and local public snapshots.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from faros_ng.core.persistence import annual_persistence
from faros_ng.core.priority import archetype_capex_threshold, archetype_params, portfolio
from faros_ng.data.adapters.worldbank import complete_site_years
from faros_ng.ui import SNAP, footer, header

header("Presentation mode")
FB = Path(__file__).resolve().parents[2] / "presentation_fallback"
index = json.loads((FB / "index.json").read_text())


def load(name: str) -> dict:
    return json.loads((FB / f"{index[name]['slug']}.output.json").read_text())


PARAM_NAMES = {"fuel_value": "fuel value", "capex": "capex", "opex": "opex", "q_routine": "routine flow",
               "availability": "availability", "capture_efficiency": "capture efficiency"}

QUESTION, VERIFY, MODES, REFUSAL, SCREEN, MONEY = (
    "1 · The question", "2 · Where to verify", "3 · Same asset, two modes", "4 · Why refusal is right",
    "5 · Synthetic screen", "6 · Where the money is")
step = st.radio("Step", [QUESTION, VERIFY, MODES, REFUSAL, SCREEN, MONEY], horizontal=True,
                label_visibility="collapsed")
st.caption("Runs from presentation_fallback/ and local data snapshots with no network. Case numbers come from "
           "synthetic case D-01, which is not any real facility.")

pub, syn = load("D-01 (public view)"), load("D-01 (synthetic)")


@st.cache_data(show_spinner=False)
def national():
    obs = pd.read_csv(SNAP / "ng_worldbank_2026_observations.csv")
    ctx = pd.read_csv(SNAP / "ng_site_context.csv")
    last = int(obs["year"].max())
    y = obs[obs["year"] == last]
    pers = annual_persistence(complete_site_years(obs), range(last - 4, last + 1))
    pf = portfolio(y, pers, ctx)
    return last, y, pf[pf["value"].notna()]


last, y, pf = national()

if step == QUESTION:
    st.markdown("### Which flares are worth recovering, and which claims can we not yet make?")
    st.markdown(f"Nigeria has **{y['flare_site_id'].nunique()} catalogued flare sites**. In {last}, "
                f"**{int(y['value'].notna().sum())}** were detected, flaring **{y['value'].sum() / 1000:.2f} bcm** "
                "(World Bank 2026 tracker). FAROS-NG ranks where verification could matter, then refuses to price "
                "any site until safety, flare duty and a destination are confirmed.")
elif step == VERIFY:
    g = pf.groupby("priority").agg(sites=("flare_site_id", "size"), volume=("value", "sum"))
    c = st.columns(4)
    for col, lvl in zip(c, ["high", "medium", "cost_sensitive", "low"]):
        col.metric(f"{lvl.replace('_', '-').capitalize()} priority", f"{int(g.loc[lvl, 'sites']) if lvl in g.index else 0} sites",
                   f"{(g.loc[lvl, 'volume'] if lvl in g.index else 0) / pf['value'].sum():.0%} of {last} volume",
                   delta_color="off")
    st.markdown("**High**: confirming that at most half of a site's observed flaring is routine would put a generic "
                "recovery package at break-even. This is where a flare-duty survey is worth paying for.")
    st.caption("Generic archetype costs are assumed (register G-01 to G-04). This is a verification priority, not "
               "an economic result for any site. Cost-sensitive: shallow-water sites big enough to fill a tie-in that would "
               f"break even at {archetype_capex_threshold('SW-TIE'):.1f} MUSD all-in capex, against "
               f"{archetype_params('SW-TIE')['capex']:.0f} MUSD assumed.")
    st.caption("This is a shortlist of where to verify first, not recoverable gas. Most high-priority sites are "
               "onshore and qualify through the small CNG archetype (G-04). Its gas value, USD "
               f"{archetype_params('ON-CNG-S')['fuel_value']:.0f}/MMBtu, is a scenario assumption with no quoted "
               "source, and the high-priority count is sensitive to it.")
elif step == MODES:
    a, b = st.columns(2)
    with a:
        st.markdown("#### PUBLIC_SCREENING")
        st.warning(pub["headline"])
        for gr in pub["required_confirmations"]:
            st.markdown(f"- **{gr['group']}** ({len(gr['items'])} items)")
        st.caption(f"run_id {pub['run_id'][:16]}…")
    with b:
        st.markdown("#### SYNTHETIC_DEMONSTRATION")
        st.success(syn["headline"])
        e = syn["per_route"]["fuel_gas_substitution"]["economics"]
        st.metric("Fuel-gas substitution NPV (MUSD)", f"{e['npv_musd']:.1f}")
        st.caption(f"run_id {syn['run_id'][:16]}…")
elif step == REFUSAL:
    st.markdown("""
- Satellite volume is **annual and duty-blind**: it cannot separate routine flaring from upset, emergency, purge or pilot flaring.
- World Bank and NOSDRA both use **VIIRS**, so they count as one confirmation, not two.
- TROPOMI methane is regional context. Over the Niger Delta, **about 1 %** of cells have a valid retrieval in the wet season.
- A failed safety gate rejects the case whatever the NPV. Nothing is traded off in a weighted score.
""")
elif step == SCREEN:
    e = syn["per_route"]["fuel_gas_substitution"]
    ec = e["economics"]
    c = st.columns(4)
    c[0].metric("NPV (MUSD)", f"{ec['npv_musd']:.1f}")
    c[1].metric("IRR", f"{ec['irr']:.1%}")
    c[2].metric("Break-even routine flow", f"{ec['break_even_flow_mmscfd']:.2f} MMscfd")
    c[3].metric("Break-even fuel value", f"${ec['break_even_fuel_value_usd_mmbtu']:.2f}/MMBtu")
    st.markdown(f"Label **{ec['label']}**. Low stress case NPV {ec['stress']['low']['npv_musd']:.1f} MUSD "
                "(probability not assigned).")
    st.markdown("Only **" + "** and **".join(PARAM_NAMES.get(v, v) for v in e.get("verification_priorities", []))
                + "** can flip this result "
                "inside their ranges: verify those first.")
    st.markdown("Conditional on: " + "; ".join(e["conditions"]))
else:
    st.markdown("""
1. **Recovered gas to a verified destination**, valued incrementally on an energy basis.
2. **Verification spend only where it changes the decision**: decision thresholds and the national priority map show where confirmation is worth buying.
3. **Methane-reporting readiness** (NUPRC Tier 2 from Q3 2026, Tier 3 by January 2027) through independent reconciliation of reported against satellite volumes.

Never from penalties or carbon credits.
""")
footer()
