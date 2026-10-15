"""Coverage-aware persistence.

Persistence = detections / valid observations (never / calendar periods).
Coverage    = valid observations / expected observations, shown separately.
Annual data can only give annual persistence; nightly persistence is not
derived from annual estimates.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import pandas as pd

LOW_COVERAGE = 0.6
DETECTION_FLOOR_MM3 = 0.0  # a year counts as detected if its volume is > this


def annual_persistence(full: pd.DataFrame, years: range, recent: int | None = None) -> pd.DataFrame:
    """full: one row per site x year with 'value' and 'missing' (from complete_site_years)."""
    yrs = list(years)[-recent:] if recent else list(years)
    d = full[full["year"].isin(yrs)].copy()
    d["valid"] = d["missing"].isna() | (d["missing"] == "zero") | (
        d["missing"] == "not_detected_during_valid_observation")
    d["detected"] = d["valid"] & (d["value"].fillna(0) > DETECTION_FLOOR_MM3)
    g = d.groupby("flare_site_id").agg(valid=("valid", "sum"), detected=("detected", "sum"))
    g["expected"] = len(yrs)
    g["coverage"] = g["valid"] / g["expected"]
    g["persistence"] = (g["detected"] / g["valid"]).where(g["valid"] > 0)  # NaN, not 0, when no valid obs
    g["low_coverage"] = g["coverage"] < LOW_COVERAGE
    g["resolution"] = "annual"
    return g.reset_index()
