"""Sentinel-5P TROPOMI CH4 and ERA5 wind via Google Earth Engine (regional context only).

The 1.1 km GEE grid is a processing grid; the native footprint is about 7 x 5.5 km.
Coverage is reported, never interpolated, and nothing here touches attribution.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import json
from pathlib import Path

from ...countries.ng.aoi import NIGER_DELTA_BBOX

PROJECT = "loyal-glass25125"
CH4 = "COPERNICUS/S5P/OFFL/L3_CH4"
BAND = "CH4_column_volume_mixing_ratio_dry_air"
ERA5 = "ECMWF/ERA5/HOURLY"
SCALE = 1113.2
SNAPSHOT = Path(__file__).resolve().parents[1] / "snapshots" / "tropomi_coverage_snapshot.json"
LINEAGE_GROUP = "TROPOMI"


def _ee():
    import ee
    ee.Initialize(project=PROJECT)
    return ee


def coverage_summary(start: str, end: str) -> dict:
    ee = _ee()
    aoi = ee.Geometry.Rectangle(list(NIGER_DELTA_BBOX))
    water = ee.Image("NOAA/NGDC/ETOPO1").select("bedrock").lt(0)
    col = ee.ImageCollection(CH4).filterBounds(aoi).filterDate(start, end).select(BAND)
    count = col.count().rename("n").unmask(0).clip(aoi)
    out = {"start": start, "end": end, "granules": col.size().getInfo(), "dataset": CH4,
           "grid_note": "1.1 km processing grid; native footprint ~7 x 5.5 km"}
    for name, region in (("onshore", water.Not()), ("offshore", water)):
        s = count.addBands(count.gt(0).rename("f")).updateMask(region).reduceRegion(
            ee.Reducer.mean(), aoi, SCALE, maxPixels=1e10, tileScale=4).getInfo()
        out[name] = {"cell_fraction_with_retrieval": s.get("f"), "mean_retrievals_per_cell": s.get("n")}
    pct = col.mean().reduceRegion(ee.Reducer.percentile([10, 50, 90]), aoi, SCALE * 5, maxPixels=1e9,
                                  bestEffort=True).getInfo()
    out["xch4_ppb_p10_p50_p90"] = [pct.get(f"{BAND}_p{p}") for p in (10, 50, 90)]
    wind = ee.ImageCollection(ERA5).filterDate(start, end).select(
        ["u_component_of_wind_10m", "v_component_of_wind_10m"]).mean().reduceRegion(
        ee.Reducer.mean(), aoi, 25000, bestEffort=True).getInfo()
    out["era5_mean_u10_v10"] = [wind.get("u_component_of_wind_10m"), wind.get("v_component_of_wind_10m")]
    return out


def mean_xch4_thumb(start: str, end: str) -> str:
    ee = _ee()
    aoi = ee.Geometry.Rectangle(list(NIGER_DELTA_BBOX))
    img = ee.ImageCollection(CH4).filterBounds(aoi).filterDate(start, end).select(BAND).mean()
    vis = img.visualize(min=1850, max=1980, palette=["2c7bb6", "abd9e9", "ffffbf", "fdae61", "d7191c"])
    land = ee.Image("NOAA/NGDC/ETOPO1").select("bedrock").gte(0).selfMask().visualize(palette=["dddddd"])
    return ee.ImageCollection([land, vis]).mosaic().getThumbURL(
        {"region": aoi, "dimensions": 900, "format": "png"})


def load_snapshot() -> list[dict]:
    return json.loads(SNAPSHOT.read_text()) if SNAPSHOT.exists() else []
