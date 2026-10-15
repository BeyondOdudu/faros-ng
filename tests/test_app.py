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
    for page in sorted((ROOT / "faros_ng/pages").glob("*.py")):
        if page.name == "__init__.py":
            continue
        at = _run(str(page), "PUBLIC_SCREENING")
        assert not at.exception, page
