"""World Bank Global Gas Flaring Tracker (2026 release) adapter.

Reads the site-level 2012-2025 workbook, verifies its checksum and returns
(a) canonical flare observations and (b) source-label attribution candidates,
kept in separate tables so operator names never become part of a flare-site ID.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path

import pandas as pd

from ...core.evidence import EvidenceClass, OperatingMode
from ...core.schemas import DatasetRecord

SOURCE_ID = "worldbank_ggft_2026"
LINEAGE_GROUP = "VIIRS"  # shared with NOSDRA tracker and VNF
ATTRIBUTION_VERSION = "wb2026-source-label-v1"

RAW_DIR = Path(__file__).resolve().parents[1] / "snapshots" / "raw" / "worldbank_2026"
SITE_FILE = "Flare-Volume-Estimates-by-individual-Flare-Location-2012-2025.xlsx"
SITE_URL = ("https://thedocs.worldbank.org/en/doc/b34e0c054bb3fe3695e70154c28eef3f-0400072026/related/"
            + SITE_FILE)
SITE_SHA256 = "8b6052d23c09584d5964d6549026961b5ee8529b9b882edb4073fd6e9bc40354"
DOWNLOADED = date(2026, 10, 15)

RECORD = DatasetRecord(
    source_id=SOURCE_ID,
    title="2012-2025 Flare Volume Estimates by Individual Flare Location",
    release="Global Gas Flaring Tracker, World Bank GFMR, 23 June 2026",
    methodology_version="2026 enhanced methodology (three NOAA VIIRS satellites, revised catalog and calibration)",
    url=SITE_URL,
    downloaded=DOWNLOADED,
    sha256=SITE_SHA256,
    lineage_group=LINEAGE_GROUP,
    licence_note="World Bank GFMR / Payne Institute EOG; cite release, methodology, download date and checksum.",
)


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_sites(path: Path | None = None, country: str = "Nigeria", verify: bool = True) -> pd.DataFrame:
    path = Path(path or RAW_DIR / SITE_FILE)
    if verify:
        got = sha256_of(path)
        if got != SITE_SHA256:
            raise ValueError(f"checksum mismatch for {path.name}: {got}")
    df = pd.read_excel(path, sheet_name="Dashboard_file", engine="openpyxl")
    if country:
        df = df[df["Country"] == country]
    return df.reset_index(drop=True)


def to_observations(df: pd.DataFrame) -> pd.DataFrame:
    """Canonical observation table (annual volume, million m3, retrieved)."""
    loc = df["Location"].str.upper().map({"ONSHORE": "onshore", "OFFSHORE": "offshore"}).fillna("unknown")
    raw = pd.to_numeric(df["Flaring Vol (million m3)"], errors="coerce")
    # A 0 in the tracker means the catalogued site had no VIIRS detection that year: a non-detection,
    # not an evidenced zero flow. Keep the value empty and say why.
    missing = pd.Series([None] * len(df), dtype=object)
    missing[raw.isna()] = "not_available"
    missing[raw == 0] = "not_detected_during_valid_observation"
    vol = raw.where(raw > 0)
    year = df["Year"].astype(int)
    out = pd.DataFrame({
        "obs_id": SOURCE_ID + ":" + df["id"].astype(str) + ":" + year.astype(str),
        "flare_site_id": "wb2026:" + df["id"].astype(str),
        "source_id": SOURCE_ID,
        "dataset_version": "2026-06-23",
        "lineage_group": LINEAGE_GROUP,
        "mode": OperatingMode.PUBLIC_SCREENING.value,
        "lat": df["lat"].astype(float),
        "lon": df["lon"].astype(float),
        "location": loc,
        "period_start": pd.to_datetime(year.astype(str) + "-01-01").dt.date,
        "period_end": pd.to_datetime(year.astype(str) + "-12-31").dt.date,
        "year": year,
        "resolution": "annual",
        "metric": "flare_volume",
        "value": vol,
        "unit": "million_m3_per_year",
        # Absent site-years (none in the 2026 release) become not_observed in complete_site_years.
        "missing": missing.values,
        "evidence": EvidenceClass.RETRIEVED.value,
        "flare_level": df.get("Flare Level"),
    })
    return out


def to_attribution(df: pd.DataFrame) -> pd.DataFrame:
    """Source-label attribution candidates (indicative, versioned separately)."""
    a = df[["id", "Field name", "Operator", "Field type"]].drop_duplicates("id").copy()
    a = a.replace({"NA": None, "*": None})  # "*" is a placeholder in the source, not a field name
    return pd.DataFrame({
        "attribution_version": ATTRIBUTION_VERSION,
        "flare_site_id": "wb2026:" + a["id"].astype(str),
        "candidate_asset": a["Field name"],
        "candidate_operator": a["Operator"],
        "field_type": a["Field type"],
        "method": "source_label",
        "distance_km": None,
        "rank": 1,
        "evidence": EvidenceClass.INFERRED.value,
        "note": "Label supplied by World Bank tracker; facility metadata may be out of date.",
    })


def complete_site_years(obs: pd.DataFrame, years: range = range(2012, 2026)) -> pd.DataFrame:
    """Expand to every site x year, marking absent years not_observed (never 0)."""
    sites = obs.drop_duplicates("flare_site_id")[["flare_site_id", "lat", "lon", "location"]]
    grid = sites.merge(pd.DataFrame({"year": list(years)}), how="cross")
    full = grid.merge(obs[["flare_site_id", "year", "value", "missing"]], on=["flare_site_id", "year"], how="left")
    full["missing"] = full["missing"].astype(object)
    absent = full["value"].isna() & full["missing"].isna()  # only rows with no source record at all
    full.loc[absent, "missing"] = "not_observed"
    return full
