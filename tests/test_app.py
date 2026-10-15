"""Streamlit AppTest: pages render, and blocked economics are suppressed in the UI.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]

LAB = str(ROOT / "faros_ng/pages/recovery_scenario_lab.py")


def _run(page: str, mode: str) -> AppTest:
    at = AppTest.from_file(page, default_timeout=60)
    at.session_state["mode"] = mode
    return at.run()


def test_public_mode_hides_economics():
    at = _run(LAB, "PUBLIC_SCREENING")
    assert not at.exception
    text = " ".join(m.value for m in at.markdown) + " ".join(w.value for w in at.warning)
    assert "Economics blocked" in text
    assert not any("NPV" in m.label for m in at.metric)


def test_synthetic_mode_shows_screen_and_banner():
    at = _run(LAB, "SYNTHETIC_DEMONSTRATION")
    assert not at.exception
    assert any("Preliminary decision support" in w.value for w in at.warning)
    assert any("NPV" in m.label for m in at.metric)


def test_safety_fail_case_shows_no_economics():
    at = AppTest.from_file(LAB, default_timeout=60)
    at.session_state["mode"] = "SYNTHETIC_DEMONSTRATION"
    at.run()
    at.selectbox[0].set_value("D-02 (safety fail)").run()
    assert not at.exception
    assert any("Rejected at the safety gate" in e.value for e in at.error)
    assert not any("NPV" in m.label for m in at.metric)


def test_all_pages_render():
    for mode in ("PUBLIC_SCREENING", "SYNTHETIC_DEMONSTRATION", "SANITIZED_OPERATOR_REVIEW"):
        for page in sorted((ROOT / "faros_ng/pages").glob("*.py")):
            if page.name == "__init__.py":
                continue
            at = _run(str(page), mode)
            assert not at.exception, (page, mode)


def test_monte_carlo_toggle_synthetic_only():
    at = _run(LAB, "SYNTHETIC_DEMONSTRATION")
    assert len(at.toggle) >= 1
    at.toggle[0].set_value(True).run()
    assert not at.exception
    assert any(m.label.startswith("P90 (low)") for m in at.metric)
    assert len(_run(LAB, "PUBLIC_SCREENING").toggle) == 0


def test_onshore_case_renders_lp():
    at = AppTest.from_file(LAB, default_timeout=60)
    at.session_state["mode"] = "SYNTHETIC_DEMONSTRATION"
    at.run()
    at.selectbox[0].set_value("O-01 (onshore synthetic)").run()
    assert not at.exception
    assert any("Allocation between competing" in s.value for s in at.subheader)


def test_operator_mode_without_upload_offers_template_only():
    at = _run(LAB, "SANITIZED_OPERATOR_REVIEW")
    assert not at.exception
    assert any("No case is loaded" in i.value for i in at.info)
    assert not any("NPV" in m.label for m in at.metric)


def test_operator_mode_with_sanitized_case_in_session():
    import json

    from faros_ng.cases import d01_synthetic
    from faros_ng.core.case import CaseInput

    data = json.loads(d01_synthetic().model_dump_json().replace('"synthetic"', '"observed"'))
    data.update(mode="SANITIZED_OPERATOR_REVIEW", case_id="OP-01", title="Sanitized", description="De-identified.")
    at = AppTest.from_file(LAB, default_timeout=60)
    at.session_state["mode"] = "SANITIZED_OPERATOR_REVIEW"
    at.session_state["operator_case"] = CaseInput.model_validate(data)
    at.run()
    assert not at.exception
    assert any("NPV" in m.label for m in at.metric)
    assert len(at.toggle) == 0  # no Monte Carlo outside synthetic mode
