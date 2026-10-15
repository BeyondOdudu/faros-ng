# Data-access spike (15 October 2026)

Author: Oduduabasi Uwah.

| Source | Result | Status |
|---|---|---|
| World Bank GGFT 2026 site-level 2012-2025 | Downloaded and parsed. SHA-256 `8b6052d2…bc40354`. Nigeria has 476 sites (373 onshore, 103 offshore), each with an estimate for every year 2012-2025. National total: 9.28 bcm (2012), 5.10 (2023), 6.60 (2025, of which 2.57 offshore and 4.03 onshore) | in use |
| TROPOMI CH4 (GEE `COPERNICUS/S5P/OFFL/L3_CH4`) | 20-27 Sep 2026: 99 granules, 0 valid retrievals. 5-12 Jan 2026: 22 % of onshore and 0.2 % of offshore cells had ≥1 retrieval. Dec 2025-Feb 2026: 42 % onshore, 11 % offshore. Jun-Sep 2026: 1.0 % onshore, 0.4 % offshore. XCH4 p10/p50/p90 in Dec-Feb: 1883 / 1932 / 1951 ppb | regional context, dry season only |
| ERA5 10 m wind (GEE `ECMWF/ERA5/HOURLY`, `ECMWF/ERA5_LAND/HOURLY`) | 168 hourly images per week. Latest image is about 6 days old. ERA5 covers offshore, ERA5-Land does not | in use |
| NOSDRA Gas Flare Tracker | `nosdra.gasflaretracker.ng` does not resolve | not_available. VIIRS lineage, so no independent confirmation |
| VIIRS Nightfire nightly | Needs the EOG academic licence (signed form sent to eog@mines.edu). Terms: no machine-readable redistribution, no sub-weekly profiles except internal or static presentation, no publishing current-year volumes before EOG | deferred |

Reproduce with `python -m scripts.spike_gee <start> <end>` and `python -m scripts.build_wb_snapshot`.
