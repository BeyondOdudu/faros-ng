"""Indicative attribution of flare sites to assets.

Geodesic distance (WGS84), alternatives always listed, never auto-picks the
nearest facility, versioned separately from flare observations.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import pandas as pd
from pyproj import Geod

GEOD = Geod(ellps="WGS84")
ATTRIBUTION_VERSION = "geodesic-k3-v1"


def geodesic_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    _, _, m = GEOD.inv(lon1, lat1, lon2, lat2)
    return m / 1000.0


def candidates(site_lat: float, site_lon: float, assets: pd.DataFrame, k: int = 3,
               max_km: float = 25.0) -> pd.DataFrame:
    """assets: columns asset, operator, lat, lon. Returns up to k alternatives, unranked by authority."""
    if assets.empty:
        return assets.assign(distance_km=[], rank=[])
    d = assets.copy()
    d["distance_km"] = [geodesic_km(site_lat, site_lon, a, b) for a, b in zip(d["lat"], d["lon"])]
    d = d[d["distance_km"] <= max_km].nsmallest(k, "distance_km")
    d["rank"] = range(1, len(d) + 1)
    d["attribution_version"] = ATTRIBUTION_VERSION
    d["note"] = "indicative alternative; proximity is not attribution"
    return d.reset_index(drop=True)
