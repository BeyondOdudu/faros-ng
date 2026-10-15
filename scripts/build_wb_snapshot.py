"""Build the Nigeria snapshot from the World Bank 2026 site-level workbook.

Writes faros_ng/data/snapshots/ng_worldbank_2026_{observations,attribution}.csv
plus a manifest with checksums. Run: python -m scripts.build_wb_snapshot

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import json
from pathlib import Path

from faros_ng.data.adapters import worldbank as wb

OUT = Path(wb.RAW_DIR).parents[1]


def main() -> None:
    df = wb.load_sites(country="Nigeria")
    obs = wb.to_observations(df)
    att = wb.to_attribution(df)
    obs_path = OUT / "ng_worldbank_2026_observations.csv"
    att_path = OUT / "ng_worldbank_2026_attribution.csv"
    obs.to_csv(obs_path, index=False)
    att.to_csv(att_path, index=False)
    manifest = {
        "raw": wb.RECORD.model_dump(mode="json"),
        "derived": {
            obs_path.name: wb.sha256_of(obs_path),
            att_path.name: wb.sha256_of(att_path),
        },
    }
    (OUT / "ng_worldbank_2026_manifest.json").write_text(json.dumps(manifest, indent=2))

    years = sorted(obs["year"].unique())
    print("sites:", obs["flare_site_id"].nunique(), "rows:", len(obs), "years:", years[0], "-", years[-1])
    print(obs.drop_duplicates("flare_site_id")["location"].value_counts().to_string())
    print("Nigeria total by year (bcm):")
    print((obs.groupby("year")["value"].sum() / 1000).round(3).to_string())
    by_loc = obs[obs["year"] == 2025].groupby("location")["value"].agg(["count", "sum"])
    print("2025 by location (million m3):\n", by_loc.round(1).to_string())
    full = wb.complete_site_years(obs)
    print("site-years not_observed:", int((full["missing"] == "not_observed").sum()), "of", len(full))


if __name__ == "__main__":
    main()
