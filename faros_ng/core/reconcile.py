"""Independent reconciliation of operator-reported flare volumes against public satellite estimates.

Purpose: readiness for NUPRC measurement-based reporting (Tier 2 from Q3 2026, Tier 3 by January 2027).
FAROS does not say which number is right. It shows where reported and satellite volumes disagree by more than
a stated screening tolerance, so that measurement and record checks go where they matter.

Satellite side: sum of the World Bank site estimates the operator links to a reporting unit (VIIRS lineage).
Reported side: operator records (operator lineage). Public observations are read-only and never overwritten.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import io

import pandas as pd

from .sanitize import _denylist, identifying_text

DEFAULT_TOLERANCE = 0.30  # assumed (register R-01); WB does not publish site-level uncertainty

CONSISTENT = "consistent_within_tolerance"
BELOW = "reported_below_satellite"
ABOVE = "reported_above_satellite"
SAT_NOT_DETECTED = "satellite_not_detected"
NOT_REPORTED = "not_reported"
BOTH_NONE = "none_reported_none_detected"

ACTION = {
    CONSISTENT: "No reconciliation action; keep the measurement plan.",
    BELOW: "Prioritise Tier 2/3 measurement here: flare meter calibration, gas balance, unmetered streams.",
    ABOVE: "Check the satellite side: unlinked flare sites, enclosed or ground flares, detection gaps.",
    SAT_NOT_DETECTED: "Reported flaring with no satellite detection: check flare type (enclosed/ground), size "
                      "below detection limit, or missing site links.",
    NOT_REPORTED: "Satellite detection with no reported volume: confirm whether the unit flared, and records.",
    BOTH_NONE: "No flaring reported and none detected.",
}

TEMPLATE_COLUMNS = ["unit_id", "year", "reported_flare_volume_mm3", "evidence", "linked_flare_site_ids"]
REPORTED_EVIDENCE = {"verified", "observed", "derived", "assumed"}


def template_csv() -> str:
    df = pd.DataFrame([{"unit_id": "UNIT-A", "year": 2025, "reported_flare_volume_mm3": "",
                        "evidence": "observed", "linked_flare_site_ids": "wb2026:s_0000;wb2026:s_0001"}],
                      columns=TEMPLATE_COLUMNS)
    return df.to_csv(index=False)


def parse_reported(text: str, known_site_ids: set[str]) -> tuple[pd.DataFrame, list[str]]:
    """Parse and screen an uploaded reporting file. Returns (rows, blocking issues)."""
    issues: list[str] = []
    df = pd.read_csv(io.StringIO(text), dtype={"unit_id": str, "linked_flare_site_ids": str, "evidence": str})
    extra = [c for c in df.columns if c not in TEMPLATE_COLUMNS]
    missing = [c for c in TEMPLATE_COLUMNS if c not in df.columns]
    if extra:
        issues.append(f"unknown columns refused: {extra}")
    if missing:
        issues.append(f"missing columns: {missing}")
    if issues:
        return df, issues
    deny = _denylist()
    for i, r in df.iterrows():
        uid = str(r["unit_id"])
        if identifying_text(uid, deny):
            issues.append(f"row {i + 2}: unit_id is not de-identified ({'; '.join(identifying_text(uid, deny))})")
        if str(r["evidence"]).strip() not in REPORTED_EVIDENCE:
            issues.append(f"row {i + 2}: evidence must be one of {sorted(REPORTED_EVIDENCE)}")
        for sid in str(r["linked_flare_site_ids"] or "").split(";"):
            sid = sid.strip()
            if sid and sid not in known_site_ids:
                issues.append(f"row {i + 2}: unknown flare site id '{sid}'")
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    df["reported_flare_volume_mm3"] = pd.to_numeric(df["reported_flare_volume_mm3"], errors="coerce")
    return df, issues


def satellite_for(site_ids: list[str], year: int, obs: pd.DataFrame) -> tuple[float | None, str]:
    """Sum of satellite estimates for linked sites in a year. Missing is never zero."""
    d = obs[(obs["flare_site_id"].isin(site_ids)) & (obs["year"] == year)]
    if d.empty:
        return None, "not_observed"
    vals = d["value"].dropna()
    if vals.empty:
        return None, "not_detected_during_valid_observation"
    return float(vals.sum()), "partial" if len(vals) < len(d) else "complete"


def classify(reported: float | None, satellite: float | None, tolerance: float) -> tuple[str, float | None]:
    if reported is None or pd.isna(reported):
        return (NOT_REPORTED if satellite else BOTH_NONE), None
    if satellite is None:
        return (SAT_NOT_DETECTED if reported > 0 else BOTH_NONE), None
    if satellite == 0:
        return SAT_NOT_DETECTED, None
    ratio = reported / satellite
    if abs(ratio - 1.0) <= tolerance:
        return CONSISTENT, ratio
    return (BELOW if ratio < 1.0 else ABOVE), ratio


def reconcile(reported: pd.DataFrame, obs: pd.DataFrame, tolerance: float = DEFAULT_TOLERANCE) -> pd.DataFrame:
    rows = []
    for r in reported.itertuples():
        sites = [s.strip() for s in str(r.linked_flare_site_ids or "").split(";") if s.strip()]
        sat, sat_status = satellite_for(sites, int(r.year), obs)
        rep = None if pd.isna(r.reported_flare_volume_mm3) else float(r.reported_flare_volume_mm3)
        status, ratio = classify(rep, sat, tolerance)
        rows.append({
            "unit_id": r.unit_id, "year": int(r.year), "linked_sites": len(sites),
            "reported_mm3": rep, "reported_evidence": r.evidence,
            "satellite_mm3": sat, "satellite_status": sat_status, "satellite_evidence": "retrieved",
            "ratio_reported_to_satellite": ratio, "status": status, "action": ACTION[status],
            "independent_lineages": 2 if (rep is not None and sat is not None) else 1,
        })
    return pd.DataFrame(rows)


def summary(rec: pd.DataFrame) -> dict:
    both = rec.dropna(subset=["reported_mm3", "satellite_mm3"])
    return {
        "unit_years": len(rec),
        "status_counts": rec["status"].value_counts().to_dict(),
        "reported_total_mm3": float(rec["reported_mm3"].sum(skipna=True)),
        "satellite_total_mm3": float(rec["satellite_mm3"].sum(skipna=True)),
        "paired_ratio": (float(both["reported_mm3"].sum() / both["satellite_mm3"].sum())
                         if len(both) and both["satellite_mm3"].sum() > 0 else None),
    }
