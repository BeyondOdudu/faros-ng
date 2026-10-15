"""Adapter and persistence tests.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import pandas as pd

from faros_ng.core.attribution import geodesic_km
from faros_ng.core.confidence import assess_site
from faros_ng.core.persistence import annual_persistence
from faros_ng.data.adapters.worldbank import complete_site_years, to_attribution, to_observations


def _wb(rows):
    return pd.DataFrame(rows, columns=["id", "lat", "lon", "Country", "BCM", "MMSCFD", "Year", "Field type",
                                       "Operator", "Field name", "Location", "Flare Level",
                                       "Flaring Vol (million m3)"])


def test_tracker_zero_is_non_detection_not_zero_flow():
    obs = to_observations(_wb([("m_1", 4.5, 5.0, "Nigeria", 0, 0, 2025, "OIL", "X", "F", "OFFSHORE", "Small", 0.0),
                               ("m_1", 4.5, 5.0, "Nigeria", 0, 0, 2024, "OIL", "X", "F", "OFFSHORE", "Small", 3.0)]))
    z = obs[obs["year"] == 2025].iloc[0]
    assert pd.isna(z["value"]) and z["missing"] == "not_detected_during_valid_observation"


def test_operator_not_in_site_id():
    df = _wb([("m_7", 4.5, 5.0, "Nigeria", 0, 0, 2025, "OIL", "SomeCo", "Field", "ONSHORE", "Small", 1.0)])
    assert "SomeCo" not in to_observations(df)["flare_site_id"].iloc[0]
    assert to_attribution(df)["candidate_operator"].iloc[0] == "SomeCo"


def test_persistence_uses_valid_denominator_and_flags_low_coverage():
    obs = pd.DataFrame({"flare_site_id": ["s"] * 2, "lat": 0, "lon": 0, "location": "onshore",
                        "year": [2024, 2025], "value": [5.0, None],
                        "missing": [None, "not_detected_during_valid_observation"]})
    p = annual_persistence(complete_site_years(obs, range(2021, 2026)), range(2021, 2026)).iloc[0]
    assert p["valid"] == 2 and p["detected"] == 1 and p["persistence"] == 0.5
    assert p["coverage"] == 0.4 and bool(p["low_coverage"])


def test_single_lineage_never_reaches_three():
    claims = assess_site(100.0, 1.0, 1.0, True, lineages=1)
    assert max(c.score for c in claims) <= 2
    assert next(c for c in claims if "duty" in c.claim).score == 0


def test_geodesic_distance():
    assert abs(geodesic_km(0, 0, 0, 1) - 111.32) < 0.1
