"""Sample ETOPO1 bathymetry/elevation at every Nigerian World Bank flare site (public, via Earth Engine).

Writes faros_ng/data/snapshots/ng_site_context.csv with an *inferred* asset context per site:
deepwater (offshore, water depth > 200 m), shallow_water (offshore, <= 200 m) or onshore.
ETOPO1 is a 1 arc-minute grid (~1.8 km), so depth near the coast is approximate.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import pandas as pd

from faros_ng.data.adapters.tropomi_gee import PROJECT
from faros_ng.ui import SNAP

DEEPWATER_M = 200.0  # deep offshore threshold used in Nigerian petroleum law (> 200 m water depth)


def main() -> None:
    import ee

    ee.Initialize(project=PROJECT)
    obs = pd.read_csv(SNAP / "ng_worldbank_2026_observations.csv")
    sites = obs.drop_duplicates("flare_site_id")[["flare_site_id", "lat", "lon", "location"]].reset_index(drop=True)
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([r.lon, r.lat]), {"flare_site_id": r.flare_site_id})
                               for r in sites.itertuples()])
    img = ee.Image("NOAA/NGDC/ETOPO1").select("bedrock")
    got = img.sampleRegions(collection=fc, scale=1852, geometries=False).getInfo()["features"]
    elev = {f["properties"]["flare_site_id"]: f["properties"].get("bedrock") for f in got}
    sites["etopo1_elevation_m"] = sites["flare_site_id"].map(elev)

    def ctx(r):
        if r.location == "onshore":
            return "onshore"
        if pd.isna(r.etopo1_elevation_m):
            return "unknown"
        return "deepwater" if -r.etopo1_elevation_m > DEEPWATER_M else "shallow_water"

    sites["asset_context_inferred"] = sites.apply(ctx, axis=1)
    # Offshore label but ETOPO1 at or above sea level: swamp / coastal sites or grid artefacts. Kept as shallow
    # water and flagged rather than silently relabelled.
    sites["label_depth_conflict"] = (sites["location"] == "offshore") & (sites["etopo1_elevation_m"] >= 0)
    sites["context_evidence"] = "inferred"
    sites["context_source"] = "World Bank location label + ETOPO1 bedrock (NOAA/NGDC/ETOPO1 via Earth Engine)"
    sites.to_csv(SNAP / "ng_site_context.csv", index=False)
    print(sites["asset_context_inferred"].value_counts().to_string())
    off = sites[sites.location == "offshore"]
    print("offshore depth m (min/median/max):", (-off.etopo1_elevation_m).min(), (-off.etopo1_elevation_m).median(),
          (-off.etopo1_elevation_m).max())


if __name__ == "__main__":
    main()
