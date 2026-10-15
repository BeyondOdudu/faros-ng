"""Missingness is first-class: a missing value is never zero.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from enum import Enum


class Missing(str, Enum):
    """Why a value is absent (or, for ZERO, why it is a genuine zero)."""

    ZERO = "zero"  # a true, evidenced zero
    NOT_DETECTED_DURING_VALID_OBSERVATION = "not_detected_during_valid_observation"
    NOT_OBSERVED = "not_observed"  # no valid observation in the window
    NOT_AVAILABLE = "not_available"  # source exists but value not supplied
    NOT_APPLICABLE = "not_applicable"
    NOT_CALCULATED = "not_calculated"  # blocked by an unknown/failed gate
    WITHHELD = "withheld"  # confidential, deliberately not shown
    UNKNOWN = "unknown"


# Statuses that may legitimately be rendered as the number 0.
NUMERIC_ZERO_STATUSES = frozenset({Missing.ZERO})

# Statuses that say "we looked and saw nothing" (still not a measured zero flow).
NON_DETECTION_STATUSES = frozenset({Missing.NOT_DETECTED_DURING_VALID_OBSERVATION})


def display(value: float | None, status: Missing | None, fmt: str = "{:,.2f}") -> str:
    """Render a value for the UI without ever turning missing into 0."""
    if status is None:
        if value is None:
            return Missing.UNKNOWN.value
        return fmt.format(value)
    if status in NUMERIC_ZERO_STATUSES:
        return fmt.format(0.0)
    return status.value.replace("_", " ")
