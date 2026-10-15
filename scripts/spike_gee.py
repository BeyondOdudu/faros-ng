"""Data-access spike: TROPOMI CH4 coverage and ERA5 wind over the Niger Delta.

Run: python -m scripts.spike_gee [start YYYY-MM-DD] [end YYYY-MM-DD]

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import sys

import ee

from faros_ng.countries.ng.aoi import NIGER_DELTA_BBOX

PROJECT = "loyal-glass25125"
CH4 = "COPERNICUS/S5P/OFFL/L3_CH4"
CH4_BAND = "CH4_column_volume_mixing_ratio_dry_air"
SCALE = 1113.2  # GEE L3 processing grid, not the native ~7 x 5.5 km footprint


def main(start: str, end: str) -> None:
    ee.Initialize(project=PROJECT)
    aoi = ee.Geometry.Rectangle(list(NIGER_DELTA_BBOX))
    # Offshore = ETOPO1 bedrock elevation below 0 m (coverage reporting only, not a legal boundary).
    water = ee.Image("NOAA/NGDC/ETOPO1").select("bedrock").lt(0)
    land = water.Not()

    col = ee.ImageCollection(CH4).filterBounds(aoi).filterDate(start, end).select(CH4_BAND)
    n = col.size().getInfo()
    print(f"TROPOMI {CH4}: {n} granule images {start}..{end}")

    # Valid retrievals per processing-grid cell; unmask so cells with none count as 0 coverage.
    count = col.count().rename("n").unmask(0).clip(aoi)
    days = col.map(lambda im: im.set("d", im.date().format("YYYY-MM-dd"))).aggregate_array("d").distinct().size()
    print("  distinct days with granules:", days.getInfo())

    for name, region in (("onshore", land), ("offshore", water)):
        img = count.addBands(count.gt(0).rename("f")).updateMask(region)
        s = img.reduceRegion(ee.Reducer.mean(), aoi, SCALE, maxPixels=1e10, tileScale=4).getInfo()
        print(f"  {name}: fraction of cells with >=1 valid retrieval = {s.get('f')}, "
              f"mean valid retrievals/cell = {s.get('n')}")

    mean_ch4 = col.mean().reduceRegion(ee.Reducer.percentile([10, 50, 90]), aoi, SCALE * 5,
                                       maxPixels=1e9, bestEffort=True).getInfo()
    print("  XCH4 ppb percentiles over valid cells:", mean_ch4)

    for era in ("ECMWF/ERA5/HOURLY", "ECMWF/ERA5_LAND/HOURLY"):
        try:
            ec = ee.ImageCollection(era).filterDate(start, end).select(
                ["u_component_of_wind_10m", "v_component_of_wind_10m"])
            k = ec.size().getInfo()
            last = ee.ImageCollection(era).sort("system:time_start", False).first().date().format().getInfo()
            print(f"ERA5 {era}: {k} hourly images in window; latest image in collection {last}")
            if k:
                m = ec.mean().reduceRegion(ee.Reducer.mean(), aoi, 25000, bestEffort=True).getInfo()
                print("  mean u10/v10 over AOI (m/s):", m)
        except Exception as e:  # report and continue: this is a spike
            print(f"ERA5 {era}: ERROR {e}")


if __name__ == "__main__":
    s = sys.argv[1] if len(sys.argv) > 1 else "2026-09-20"
    e = sys.argv[2] if len(sys.argv) > 2 else "2026-09-27"
    main(s, e)
