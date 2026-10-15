"""Build public asset candidates for indicative attribution: every World Bank-labelled flare site as a point.

For a given site, alternatives are the field labels carried by its *neighbouring* flare sites, each at the distance
of its nearest labelled neighbour (the site itself excluded, so a site's own label is never self-confirming).
This handles labels that span many dispersed flares, where a centroid would mislead. Writes
faros_ng/countries/ng/asset_candidates.csv.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import pandas as pd

from faros_ng.ui import SNAP

OUT = SNAP.parents[1] / "countries" / "ng" / "asset_candidates.csv"


def main() -> None:
    obs = pd.read_csv(SNAP / "ng_worldbank_2026_observations.csv").drop_duplicates("flare_site_id")
    att = pd.read_csv(SNAP / "ng_worldbank_2026_attribution.csv")
    d = obs[["flare_site_id", "lat", "lon"]].merge(att, on="flare_site_id").dropna(subset=["candidate_asset"])
    out = pd.DataFrame({"asset": d["candidate_asset"], "operator": d["candidate_operator"],
                        "field_type": d["field_type"], "flare_site_id": d["flare_site_id"],
                        "lat": d["lat"].round(5), "lon": d["lon"].round(5),
                        "source": "wb2026 source label of a neighbouring flare site", "evidence": "inferred"})
    out = out.sort_values(["asset", "flare_site_id"])
    out.to_csv(OUT, index=False)
    print(len(out), "labelled site points,", out["asset"].nunique(), "field labels ->", OUT)


if __name__ == "__main__":
    main()
