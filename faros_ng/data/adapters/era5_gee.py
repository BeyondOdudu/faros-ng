"""ECMWF ERA5 10 m wind via Google Earth Engine (regional context for methane interpretation only).

ECMWF/ERA5/HOURLY covers land and sea (ERA5-Land does not cover offshore). Latency is about six days.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import math

from ...countries.ng.aoi import NIGER_DELTA_BBOX

PROJECT = "loyal-glass25125"
COLLECTION = "ECMWF/ERA5/HOURLY"
BANDS = ["u_component_of_wind_10m", "v_component_of_wind_10m"]
SCALE_M = 25000
LINEAGE_GROUP = "ERA5"


def wind_speed(u: float, v: float) -> float:
    return math.hypot(u, v)


def wind_from_deg(u: float, v: float) -> float:
    """Meteorological direction the wind blows FROM, degrees clockwise from north."""
    return (270.0 - math.degrees(math.atan2(v, u))) % 360.0


def mean_wind(start: str, end: str, ee_module=None, bbox=NIGER_DELTA_BBOX) -> dict:
    """Mean u10/v10 over the AOI for [start, end). Returns u, v, speed and direction-from."""
    ee = ee_module
    if ee is None:
        import ee as ee  # noqa: PLW0127
        ee.Initialize(project=PROJECT)
    aoi = ee.Geometry.Rectangle(list(bbox))
    m = (ee.ImageCollection(COLLECTION).filterDate(start, end).select(BANDS).mean()
         .reduceRegion(ee.Reducer.mean(), aoi, SCALE_M, bestEffort=True).getInfo())
    u, v = m.get(BANDS[0]), m.get(BANDS[1])
    if u is None or v is None:
        return {"u10": None, "v10": None, "speed": None, "from_deg": None, "missing": "not_available"}
    return {"u10": u, "v10": v, "speed": wind_speed(u, v), "from_deg": wind_from_deg(u, v), "missing": None}
