"""FAROS as a product: how value is created, who would pay, and a 90-day operator pilot.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import streamlit as st

from faros_ng.ui import footer, header

header("FAROS as a product")

st.subheader("How do we make money from this?")
st.markdown("""
Value comes from three places, and **never** from penalties or carbon credits:

1. **Recovered gas routed to a verified destination.** It is valued incrementally on an energy basis
   (delivered volume × LHV ratio × fuel value, minus recovery power and OPEX), with one benefit basis per
   molecule.
2. **Spending verification money only where it can change a decision.** Break-even flow and price, the
   tornado and value-of-information tests show which confirmation is worth paying for, and which candidates
   to drop before money is spent on them.
3. **Readiness for measurement-based methane reporting.** NUPRC moves to Tier 2 from Q3 2026 and Tier 3 by
   January 2027 (dated context, not a cost or penalty in the model). FAROS gives an independent screening and
   reconciliation layer between satellite intelligence and operator records.
""")

st.subheader("Who would pay")
c1, c2, c3 = st.columns(3)
c1.markdown("**Operators**  \nScreen their own portfolio, focus verification budget, and reconcile reported "
            "flaring against independent public signals.")
c2.markdown("**Gas-commercialisation bidders**  \nPre-screen flare sites before bidding, so effort goes to "
            "candidates whose evidence and routes can hold up.")
c3.markdown("**Lenders and co-venturers**  \nAn independent, auditable screen of claimed recovery volumes, with "
            "explicit evidence classes and refusal conditions.")

st.caption("Selling FAROS would need commercial data licences. The Earth Engine project used here is registered "
           "for noncommercial use, and the VIIRS Nightfire licence applied for is academic. A paid pilot would "
           "start by putting commercial licences in place and confirming the terms of every data source.")

st.subheader("90-day operator pilot")
st.markdown("""
| Days | Work | Operator provides | Output |
|---|---|---|---|
| 0-30 | Portfolio screen in public mode; agree confidentiality and data sanitisation | Asset list (sanitised), NDA | Candidate shortlist with coverage and lineage |
| 31-60 | Sanitized operator review on 2-3 candidates | Flare-duty split, metered routine flow, safety-design confirmations | Gate outcomes, route screen, admitted routes |
| 61-90 | Scenario economics and verification plan | Destination constraints, costs | Screening economics or justified refusal, value-of-information ranking, reporting reconciliation note |

Success measure: verification spend concentrated on candidates that could change a decision, and every
result traceable to a run_id.
""")
footer()
