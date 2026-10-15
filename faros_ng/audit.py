"""Append-only action and audit log (JSON lines, local to this machine).

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

LOG = Path(os.environ.get("FAROS_AUDIT_LOG", Path(__file__).resolve().parents[1] / "audit" / "audit_log.jsonl"))


def record(action: str, mode: str, **fields) -> None:
    LOG.parent.mkdir(exist_ok=True)
    entry = {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "action": action, "mode": mode, **fields}
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, default=str) + "\n")


def read(limit: int = 500) -> list[dict]:
    if not LOG.exists():
        return []
    lines = LOG.read_text(encoding="utf-8").splitlines()[-limit:]
    return [json.loads(x) for x in lines if x.strip()]
