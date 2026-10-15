"""Model assurance: live invariant checks, deliberate failure cases and the assumption register.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import math
from pathlib import Path

import pandas as pd
import streamlit as st

from faros_ng.cases import ALL_CASES, d01_public, d01_synthetic
from faros_ng.core.decision import evaluate_case
from faros_ng.core.evidence import EvidenceClass, ModeViolation, OperatingMode, check_mode_write
from faros_ng.core.missingness import Missing
from faros_ng.core.schemas import Quantity, make_run_id
from faros_ng.ui import footer, header

header("Model assurance")
ROOT = Path(__file__).resolve().parents[2]


def check(name: str, fn) -> dict:
    try:
        ok, detail = fn()
    except Exception as exc:  # a crash is a failed check, shown as such
        ok, detail = False, f"{exc.__class__.__name__}: {exc}"
    return {"check": name, "result": "pass" if ok else "FAIL", "detail": detail}


def _balance():
    r = evaluate_case(d01_synthetic())
    worst = max(abs(e["flow"]["balance_residual"]) for e in r["per_route"].values())
    return worst < 1e-9, f"max residual {worst:.1e} MMscfd"


def _missing():
    try:
        Quantity.absent("MMscfd", Missing.NOT_OBSERVED).number
        return False, "missing value was usable as a number"
    except ValueError:
        return True, "missing raises instead of becoming 0"


def _mode():
    try:
        check_mode_write(OperatingMode.PUBLIC_SCREENING, OperatingMode.PUBLIC_SCREENING,
                         EvidenceClass.RETRIEVED, EvidenceClass.SYNTHETIC)
        return False, "synthetic overwrote a public observation"
    except ModeViolation:
        return True, "synthetic-over-public write refused"


def _runid():
    a, b = make_run_id({}, d01_synthetic()), make_run_id({}, d01_synthetic())
    c = evaluate_case(d01_public())["run_id"]
    return a == b and a != c, f"stable {a[:12]}…, public view differs {c[:12]}…"


def _no_value_leak():
    bad = []
    for name, fn in ALL_CASES.items():
        txt = str(evaluate_case(fn())).lower()
        for phrase in ("recommended investment", "avoided penalty"):
            if phrase in txt:
                bad.append(f"{name}: {phrase}")
    return not bad, "none found" if not bad else "; ".join(bad)


def _blocked():
    r = evaluate_case(d01_public())
    return r["decision"] == "economics_blocked" and "per_route" not in r, r["headline"]


def _safety():
    from faros_ng.cases import d02_safety_fail
    r = evaluate_case(d02_safety_fail())
    return r["decision"] == "rejected", r["headline"]


def _econ_flags():
    r = evaluate_case(d01_synthetic())
    ok = all(not e["economics"]["regulatory_cost_included"] and not e["economics"]["carbon_credit_included"]
             for e in r["per_route"].values())
    return ok, "regulatory_cost_included=False, carbon_credit_included=False"


def _npv_at_breakeven():
    from faros_ng.core import economics as ec
    r = evaluate_case(d01_synthetic())
    e = r["per_route"]["fuel_gas_substitution"]["economics"]
    return math.isfinite(e["npv_musd"]) and e["break_even_flow_mmscfd"] is not None, (
        f"break-even routine flow {e['break_even_flow_mmscfd']:.3f} MMscfd")


checks = [check(n, f) for n, f in [
    ("Flow balance closes (routine = delivered + unrecovered + reject)", _balance),
    ("Missing is never zero", _missing),
    ("Synthetic never overwrites public", _mode),
    ("run_id deterministic and mode-sensitive", _runid),
    ("Public mode returns justified refusal, economics hidden", _blocked),
    ("Safety fail rejects regardless of NPV (D-02)", _safety),
    ("No regulatory cost or carbon credit in value", _econ_flags),
    ("No 'recommended investment' or 'avoided penalty' anywhere", _no_value_leak),
    ("Break-even flow solvable for D-01", _npv_at_breakeven),
]]
df = pd.DataFrame(checks)
n_fail = (df["result"] == "FAIL").sum()
(st.success if n_fail == 0 else st.error)(f"{len(df) - n_fail} of {len(df)} live invariant checks pass.")
st.dataframe(df, hide_index=True, use_container_width=True)

st.subheader("Deliberate failure cases")
st.dataframe(pd.DataFrame([{"case": n, "decision": (r := evaluate_case(f()))["decision"],
                            "label": r["economics_label"], "headline": r["headline"]}
                           for n, f in ALL_CASES.items()]), hide_index=True, use_container_width=True)
st.caption("The automated suite (pytest) covers these plus the equations, the tornado, the LP residual, and "
           "Streamlit AppTest checks that blocked economics never render.")

for doc in ("assumption_register.md", "data_access_spike.md", "validation_and_limitations.md"):
    p = ROOT / "docs" / doc
    if p.exists():
        with st.expander(doc.replace("_", " ").replace(".md", "").capitalize()):
            st.markdown(p.read_text(encoding="utf-8"))
footer()
