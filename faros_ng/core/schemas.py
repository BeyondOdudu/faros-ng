"""Pydantic schemas shared by the engine, adapters and pages.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import hashlib
import json
from datetime import date
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .evidence import EvidenceClass, OperatingMode
from .missingness import Missing

ENGINE_VERSION = "0.3.0"
ASSUMPTION_VERSION = "AR-2026-10-15c"

BANNER = ("Preliminary decision support. Not facility attribution, regulatory accounting, "
          "detailed design or investment approval.")
SUBTITLE = "Evidence-aware flare screening and recovery scenario support."
CREDIT = "Built by Oduduabasi Uwah"


class Quantity(BaseModel):
    """A number that always carries its evidence class and missingness."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    value: float | None = None
    unit: str
    evidence: EvidenceClass
    missing: Missing | None = None  # None means a real, present value
    source_id: str | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _consistent(self) -> "Quantity":
        if self.value is None and self.missing is None:
            raise ValueError("value is None: a missingness reason is required (missing is never zero)")
        if self.missing is not None and self.missing != Missing.ZERO and self.value is not None:
            raise ValueError(f"missing={self.missing.value} must not carry a numeric value")
        if self.missing == Missing.ZERO and self.value not in (0, 0.0, None):
            raise ValueError("missing=zero requires value 0")
        return self

    @property
    def is_present(self) -> bool:
        return self.missing is None or self.missing == Missing.ZERO

    @property
    def number(self) -> float:
        """Numeric value; raises rather than silently treating missing as 0."""
        if self.missing == Missing.ZERO:
            return 0.0
        if self.missing is not None or self.value is None:
            raise ValueError(f"no numeric value: {self.missing.value if self.missing else 'unknown'}")
        return float(self.value)

    @classmethod
    def absent(cls, unit: str, why: Missing, evidence: EvidenceClass = EvidenceClass.ASSUMED,
               note: str | None = None) -> "Quantity":
        return cls(value=None, unit=unit, evidence=evidence, missing=why, note=note)


class Location(str, Enum):
    ONSHORE = "onshore"
    OFFSHORE = "offshore"
    UNKNOWN = "unknown"


class TemporalResolution(str, Enum):
    ANNUAL = "annual"
    MONTHLY = "monthly"
    NIGHTLY = "nightly"


class FlareObservation(BaseModel):
    """One row of the canonical observation table.

    Operator name is deliberately absent: attribution is versioned separately.
    """

    obs_id: str
    flare_site_id: str  # source-native site key, e.g. "wb2026:m_1234"
    source_id: str  # e.g. "worldbank_ggft_2026"
    dataset_version: str
    lineage_group: str  # e.g. "VIIRS" for World Bank, NOSDRA and VNF alike
    mode: OperatingMode
    lat: float
    lon: float
    location: Location
    period_start: date
    period_end: date
    resolution: TemporalResolution
    metric: str  # e.g. "flare_volume"
    value: float | None
    unit: str
    missing: Missing | None = None
    evidence: EvidenceClass


class AttributionCandidate(BaseModel):
    """Indicative link from a flare site to an asset. Never a determination."""

    attribution_version: str
    flare_site_id: str
    candidate_asset: str
    candidate_operator: str | None
    method: Literal["source_label", "geodesic_nearest_k", "operator_confirmed"]
    distance_km: float | None = None
    rank: int | None = None
    evidence: EvidenceClass = EvidenceClass.INFERRED
    note: str | None = None


class DatasetRecord(BaseModel):
    source_id: str
    title: str
    release: str
    methodology_version: str
    url: str
    downloaded: date
    sha256: str
    lineage_group: str
    licence_note: str


class EvidenceManifest(BaseModel):
    datasets: list[DatasetRecord] = Field(default_factory=list)


def canonical_json(obj: Any) -> str:
    if isinstance(obj, BaseModel):
        obj = obj.model_dump(mode="json")
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, default=str)


def make_run_id(datasets: Any, inputs: Any, assumption_version: str = ASSUMPTION_VERSION,
                engine_version: str = ENGINE_VERSION) -> str:
    payload = {
        "datasets": datasets.model_dump(mode="json") if isinstance(datasets, BaseModel) else datasets,
        "inputs": inputs.model_dump(mode="json") if isinstance(inputs, BaseModel) else inputs,
        "assumption_version": assumption_version,
        "engine_version": engine_version,
    }
    return hashlib.sha256(canonical_json(payload).encode("ascii")).hexdigest()
