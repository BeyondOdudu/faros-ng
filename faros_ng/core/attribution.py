"""Indicative attribution of flare sites to assets.

Geodesic distance (WGS84), alternatives always listed, never auto-picks the
nearest facility, versioned separately from flare observations.

Method (geodesic-neighbour-k3-v2): the alternatives for a site are the field labels carried by neighbouring
labelled flare sites, each at the distance of its nearest neighbour with that label. The site itself is excluded,
so its own source label can only appear if another nearby flare carries it too.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import pandas as pd
from pyproj import Geod

GEOD = Geod(ellps="WGS84")
ATTRIBUTION_VERSION = "geodesic-neighbour-k3-v2"
DEFAULT_K = 3
DEFAULT_MAX_KM = 25.0
COLUMNS = ["asset", "operator", "distance_km", "distance_order", "nearest_labelled_site", "matches_source_label",
           "attribution_version", "evidence", "note"]


def geodesic_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    _, _, m = GEOD.inv(lon1, lat1, lon2, lat2)
    return m / 1000.0


def candidates(site_lat: float, site_lon: float, assets: pd.DataFrame, k: int = DEFAULT_K,
               max_km: float = DEFAULT_MAX_KM, source_label: str | None = None,
               exclude_site_id: str | None = None) -> pd.DataFrame:
    """assets: one row per labelled point (asset, operator, lat, lon[, flare_site_id]).

    Returns up to k field labels within max_km, ordered by distance only. Proximity is not attribution, and no
    candidate is ever selected automatically.
    """
    d = assets.copy()
    if exclude_site_id is not None and "flare_site_id" in d:
        d = d[d["flare_site_id"] != exclude_site_id]
    if d.empty:
        return pd.DataFrame(columns=COLUMNS)
    d["distance_km"] = [geodesic_km(site_lat, site_lon, a, b) for a, b in zip(d["lat"], d["lon"])]
    d = d[d["distance_km"] <= max_km]
    if d.empty:
        return pd.DataFrame(columns=COLUMNS)
    d = d.sort_values("distance_km").drop_duplicates("asset").head(k).copy()  # nearest point per label
    d["distance_order"] = range(1, len(d) + 1)
    d["nearest_labelled_site"] = d["flare_site_id"] if "flare_site_id" in d else None
    d["matches_source_label"] = d["asset"].eq(source_label) if source_label else False
    d["attribution_version"] = ATTRIBUTION_VERSION
    d["evidence"] = "inferred"
    d["note"] = "indicative alternative; proximity is not attribution"
    return d.reset_index(drop=True)[COLUMNS]
