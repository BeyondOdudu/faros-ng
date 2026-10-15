"""Evidence classes, operating modes and the weakest-input rule.

A result is never more certain than its weakest input.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from enum import Enum
from typing import Iterable


class EvidenceClass(str, Enum):
    VERIFIED = "verified"  # confirmed by an accountable party with records
    OBSERVED = "observed"  # direct instrument observation
    RETRIEVED = "retrieved"  # value from a published third-party dataset
    DERIVED = "derived"  # calculated from observed/retrieved values
    INFERRED = "inferred"  # judgement from indirect evidence
    ASSUMED = "assumed"  # engineering default, documented in the register
    SCENARIO = "scenario"  # user-chosen what-if value
    SYNTHETIC = "synthetic"  # fabricated demonstration value


# Higher rank = more certain.
_RANK = {
    EvidenceClass.VERIFIED: 7,
    EvidenceClass.OBSERVED: 6,
    EvidenceClass.RETRIEVED: 5,
    EvidenceClass.DERIVED: 4,
    EvidenceClass.INFERRED: 3,
    EvidenceClass.ASSUMED: 2,
    EvidenceClass.SCENARIO: 1,
    EvidenceClass.SYNTHETIC: 0,
}


def rank(ec: EvidenceClass) -> int:
    return _RANK[EvidenceClass(ec)]


def weakest(classes: Iterable[EvidenceClass]) -> EvidenceClass:
    classes = [EvidenceClass(c) for c in classes]
    if not classes:
        raise ValueError("weakest() needs at least one evidence class")
    return min(classes, key=rank)


def combine(classes: Iterable[EvidenceClass]) -> EvidenceClass:
    """Evidence class of a value computed from `classes`.

    The result is the weakest input, and a calculation can at best be DERIVED.
    """
    w = weakest(classes)
    return w if rank(w) <= rank(EvidenceClass.DERIVED) else EvidenceClass.DERIVED


class OperatingMode(str, Enum):
    PUBLIC_SCREENING = "PUBLIC_SCREENING"
    SANITIZED_OPERATOR_REVIEW = "SANITIZED_OPERATOR_REVIEW"
    SYNTHETIC_DEMONSTRATION = "SYNTHETIC_DEMONSTRATION"


MODE_LABELS = {
    OperatingMode.PUBLIC_SCREENING: "Public screening: public data only",
    OperatingMode.SANITIZED_OPERATOR_REVIEW: "Sanitized operator review: operator-supplied, de-identified inputs",
    OperatingMode.SYNTHETIC_DEMONSTRATION: "Synthetic demonstration: fabricated inputs, not a real facility",
}


class ModeViolation(ValueError):
    """Raised when a value would cross operating modes silently."""


def check_mode_write(target_mode: OperatingMode, value_mode: OperatingMode, target_ec: EvidenceClass | None,
                     value_ec: EvidenceClass) -> None:
    """Refuse cross-mode writes and synthetic-over-public overwrites."""
    if OperatingMode(target_mode) != OperatingMode(value_mode):
        raise ModeViolation(f"value from {value_mode} cannot enter a {target_mode} record")
    if value_ec == EvidenceClass.SYNTHETIC and target_ec in (
        EvidenceClass.OBSERVED, EvidenceClass.RETRIEVED, EvidenceClass.VERIFIED
    ):
        raise ModeViolation("a synthetic input can never overwrite a public observation")
