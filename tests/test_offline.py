"""Offline rehearsal: every page must render with all outbound network access blocked.

Only loopback connections are allowed, as on a presentation laptop with Wi-Fi off. Earth Engine, tile servers
and web sources must fail gracefully, never crash a page.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import socket
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = sorted(p for p in (ROOT / "faros_ng" / "pages").glob("*.py") if p.name != "__init__.py")
MODES = ("PUBLIC_SCREENING", "SANITIZED_OPERATOR_REVIEW", "SYNTHETIC_DEMONSTRATION")


@pytest.fixture
def no_network(monkeypatch):
    real_connect = socket.socket.connect

    def guarded(self, address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in ("127.0.0.1", "::1", "localhost"):
            raise OSError(f"network blocked in offline rehearsal: {host}")
        return real_connect(self, address)

    def no_dns(*args, **kwargs):
        raise socket.gaierror("DNS blocked in offline rehearsal")

    monkeypatch.setattr(socket.socket, "connect", guarded)
    monkeypatch.setattr(socket, "getaddrinfo", no_dns)
    monkeypatch.setenv("FAROS_OFFLINE", "1")


@pytest.mark.parametrize("mode", MODES)
def test_every_page_renders_offline(no_network, mode):
    for page in PAGES:
        at = AppTest.from_file(str(page), default_timeout=60)
        at.session_state["mode"] = mode
        at.run()
        assert not at.exception, (page.name, mode, at.exception)


def test_presentation_steps_render_offline(no_network):
    at = AppTest.from_file(str(ROOT / "faros_ng/pages/presentation_mode.py"), default_timeout=60)
    at.session_state["mode"] = "PUBLIC_SCREENING"
    at.run()
    for step in at.radio[0].options:
        at.radio[0].set_value(step).run()
        assert not at.exception, step


def test_methane_live_query_fails_gracefully_offline(no_network):
    at = AppTest.from_file(str(ROOT / "faros_ng/pages/methane_context.py"), default_timeout=60)
    at.session_state["mode"] = "PUBLIC_SCREENING"
    at.run()
    at.button[0].click().run()
    assert not at.exception
    assert any("not_available" in w.value for w in at.warning)


def test_nosdra_probe_reports_not_available_offline(no_network):
    from faros_ng.data.adapters import nosdra
    assert nosdra.probe(timeout_s=1)["status"] == "not_available"
