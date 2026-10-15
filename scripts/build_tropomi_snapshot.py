"""Precompute TROPOMI coverage summaries so the methane page works offline.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import json

from faros_ng.data.adapters import tropomi_gee as t

WINDOWS = [
    ("2025-12-01", "2026-03-01", "Dry season (Dec-Feb)"),
    ("2026-03-01", "2026-06-01", "Transition (Mar-May)"),
    ("2026-06-01", "2026-10-01", "Wet season (Jun-Sep)"),
]


def main() -> None:
    rows = []
    for s, e, label in WINDOWS:
        r = t.coverage_summary(s, e)
        r["label"] = label
        rows.append(r)
        print(label, r["onshore"], r["offshore"])
    t.SNAPSHOT.write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
