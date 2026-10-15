"""NOSDRA Nigerian Gas Flare Tracker adapter.

Status on 2026-10-15: the tracker host did not resolve, so no export is available (`not_available`).
Even when reachable, NOSDRA values derive from VIIRS, the same lineage as the World Bank tracker, so they can
never count as an independent confirmation.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import socket
from datetime import date

SOURCE_ID = "nosdra_gas_flare_tracker"
LINEAGE_GROUP = "VIIRS"
HOST = "nosdra.gasflaretracker.ng"
URL = f"https://{HOST}/data.html"
LAST_CHECKED = date(2026, 10, 15)
LAST_STATUS = "not_available"
NOTE = ("Host did not resolve when checked. Shares VIIRS lineage with the World Bank tracker: never an "
        "independent confirmation.")


def probe(timeout_s: float = 5.0) -> dict:
    """Check whether the tracker host resolves and answers. Network errors are reported, never raised."""
    out = {"source_id": SOURCE_ID, "host": HOST, "checked": date.today().isoformat(), "lineage_group": LINEAGE_GROUP}
    try:
        socket.setdefaulttimeout(timeout_s)
        socket.gethostbyname(HOST)
    except OSError as exc:
        return {**out, "status": "not_available", "detail": f"DNS: {exc.__class__.__name__}"}
    try:
        import requests

        r = requests.get(URL, timeout=timeout_s)
        return {**out, "status": "reachable" if r.ok else "not_available", "detail": f"HTTP {r.status_code}"}
    except Exception as exc:  # report, never raise: this is an availability probe
        return {**out, "status": "not_available", "detail": exc.__class__.__name__}


def record() -> dict:
    return {"source_id": SOURCE_ID, "lineage_group": LINEAGE_GROUP, "status": LAST_STATUS,
            "last_checked": LAST_CHECKED.isoformat(), "url": URL, "note": NOTE}
