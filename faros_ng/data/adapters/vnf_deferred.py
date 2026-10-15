"""VIIRS Nightfire (VNF) nightly data: deferred until the EOG academic licence is approved.

Licence terms that shape this adapter (EOG VNF Academic Data Use License, 26 January 2026):
* no redistribution of VNF data in machine-readable or bulk-downloadable form;
* no temporal profiles shorter than weekly, except internal use or static, non-downloadable presentation;
* no public disclosure of current or previous year flare volumes before EOG publishes them;
* every product made with VNF carries NOTICE below, and reports cite the EOG papers.

Raw VNF files belong in data/snapshots/raw/vnf/, which is gitignored and must never be committed.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import os
from pathlib import Path

SOURCE_ID = "eog_vnf_nightly_v4"
LINEAGE_GROUP = "VIIRS"
RAW_DIR = Path(__file__).resolve().parents[1] / "snapshots" / "raw" / "vnf"
LICENCE_ENV = "FAROS_VNF_LICENSED"  # set to "1" only after EOG approves the licence
STATUS = "deferred"
NOTICE = ("This product was made utilizing VIIRS Nightfire (VNF) nightly data produced by the Earth Observation "
          "Group, Payne Institute for Public Policy, Colorado School of Mines.")
SHORT_CREDIT = "Source: VIIRS Nightfire, Colorado School of Mines."
CITATION = ("Elvidge, C.D., Zhizhin, M., Hsu, F.-C., and Baugh, K.E. 2013. VIIRS Nightfire: Satellite Pyrometry at "
            "Night. Remote Sensing 5 (9): 4423-4449. https://doi.org/10.3390/rs5094423")
MIN_PUBLIC_PROFILE_STEP_DAYS = 7


class VNFDeferred(RuntimeError):
    """Raised when VNF data is requested before the licence and local files are in place."""


def licensed() -> bool:
    return os.environ.get(LICENCE_ENV) == "1"


def in_use() -> bool:
    """True only when licensed AND local nightly files exist: drives the VNF notice in README/footer."""
    return licensed() and RAW_DIR.exists() and any(RAW_DIR.glob("*.csv*"))


def load_nightly(*_args, **_kwargs):
    if not licensed():
        raise VNFDeferred("VNF nightly data is deferred: EOG academic licence not yet approved "
                          f"(set {LICENCE_ENV}=1 only after approval).")
    if not in_use():
        raise VNFDeferred(f"Licensed, but no VNF files found in {RAW_DIR}.")
    raise NotImplementedError("Nightly persistence parser to be built once licensed files are available.")


def check_public_profile_step(step_days: int, internal_or_static: bool) -> None:
    """Licence guard: sub-weekly profiles only for internal use or static, non-downloadable presentation."""
    if step_days < MIN_PUBLIC_PROFILE_STEP_DAYS and not internal_or_static:
        raise PermissionError("VNF licence: public time steps shorter than weekly are not permitted.")
