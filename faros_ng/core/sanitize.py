"""Mode-consistency guard and sanitization screen for case inputs.

* Synthetic values may appear only in SYNTHETIC_DEMONSTRATION.
* Operator-verified values may not appear in PUBLIC_SCREENING.
* A sanitized operator case must not carry coordinates, licence numbers or real
  facility names; such a file is refused, not silently cleaned.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator

from pydantic import BaseModel

from .evidence import EvidenceClass, ModeViolation, OperatingMode

DENYLIST_FILE = Path(__file__).resolve().parents[1] / "countries" / "ng" / "sanitization_denylist.txt"

COORD = re.compile(r"(?<![\d.])-?\d{1,3}\.\d{3,}\s*°?\s*[NSEW]?\b|\b(lat|lon|latitude|longitude|easting|northing)\b",
                   re.IGNORECASE)
LICENCE = re.compile(r"\b(OML|OPL|PML|PPL)\s*-?\s*\d+\b", re.IGNORECASE)


def _walk(obj, path: str = "") -> Iterator[tuple[str, object]]:
    if isinstance(obj, BaseModel):
        yield path, obj
        for name in type(obj).model_fields:
            yield from _walk(getattr(obj, name), f"{path}.{name}" if path else name)
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            yield from _walk(v, f"{path}[{i}]")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk(v, f"{path}.{k}")
    else:
        yield path, obj


def evidence_classes(case: BaseModel) -> list[tuple[str, EvidenceClass]]:
    out = []
    for path, v in _walk(case):
        if isinstance(v, BaseModel):
            for field in ("evidence", "duty_evidence"):
                ec = getattr(v, field, None)
                if isinstance(ec, EvidenceClass):
                    out.append((f"{path}.{field}", ec))
    return out


def validate_case_mode(case) -> None:
    mode = OperatingMode(case.mode)
    for path, ec in evidence_classes(case):
        if ec == EvidenceClass.SYNTHETIC and mode != OperatingMode.SYNTHETIC_DEMONSTRATION:
            raise ModeViolation(f"{path} is synthetic but the case is {mode.value}: synthetic values never "
                                "cross into public or operator modes")
        if ec == EvidenceClass.VERIFIED and mode == OperatingMode.PUBLIC_SCREENING:
            raise ModeViolation(f"{path} is operator-verified but the case is PUBLIC_SCREENING")


def _denylist() -> list[str]:
    if not DENYLIST_FILE.exists():
        return []
    return [w.strip() for w in DENYLIST_FILE.read_text(encoding="utf-8").splitlines()
            if w.strip() and not w.startswith("#")]


def identifying_text(v: str, deny: list[str] | None = None) -> list[str]:
    """Reasons a free-text value could identify a real facility (empty list = none found)."""
    deny = _denylist() if deny is None else deny
    out = []
    if COORD.search(v):
        out.append("looks like a coordinate or location reference")
    if LICENCE.search(v):
        out.append("contains a licence/lease number")
    out += [f"contains the identifying name '{w}'" for w in deny
            if re.search(rf"\b{re.escape(w)}\b", v, re.IGNORECASE)]
    return out


def sanitization_issues(case) -> list[str]:
    """Blocking issues for a SANITIZED_OPERATOR_REVIEW case (empty list = acceptable)."""
    issues = []
    deny = _denylist()
    for path, v in _walk(case):
        if not isinstance(v, str) or path.endswith(("unit", "mode", "evidence", "missing", "duty", "route",
                                                    "asset_context", "state", "duty_evidence")):
            continue
        issues += [f"{path}: {reason}" for reason in identifying_text(v, deny)]
    return issues
