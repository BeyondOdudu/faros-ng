"""Presentation-day pre-flight: one GO / NO-GO for FAROS-NG.

Run:  python -m scripts.preflight            (offline-safe checks)
      python -m scripts.preflight --online   (also checks internet tiles and Earth Engine)
      python -m scripts.preflight --tests    (also runs the full test suite)

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

import hashlib
import importlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "faros_ng" / "data" / "snapshots"
FB = ROOT / "presentation_fallback"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    online, run_tests = "--online" in sys.argv, "--tests" in sys.argv
    sys.path.insert(0, str(ROOT))

    # 1. Packages pinned in requirements.txt import at the pinned versions.
    pins = {}
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        if "==" in line and not line.startswith("#"):
            name, ver = line.split("==")
            pins[name.strip()] = ver.strip()
    modules = {"streamlit": "streamlit", "pandas": "pandas", "numpy": "numpy", "pydantic": "pydantic",
               "plotly": "plotly", "pyproj": "pyproj", "pulp": "pulp", "pyarrow": "pyarrow", "openpyxl": "openpyxl"}
    for pkg, mod in modules.items():
        try:
            m = importlib.import_module(mod)
            v = getattr(m, "__version__", "?")
            check(f"import {pkg}", v == pins.get(pkg, v), f"{v} (pinned {pins.get(pkg, '-')})")
        except Exception as exc:  # report every failure
            check(f"import {pkg}", False, f"{exc.__class__.__name__}: {exc}")

    # 2. Data snapshots present and matching their manifest checksums.
    man = json.loads((SNAP / "ng_worldbank_2026_manifest.json").read_text())
    for name, digest in man["derived"].items():
        p = SNAP / name
        check(f"snapshot {name}", p.exists() and sha(p) == digest, "checksum ok" if p.exists() else "missing")
    for name in ("ng_site_context.csv", "tropomi_coverage_snapshot.json"):
        check(f"snapshot {name}", (SNAP / name).exists())
    check("asset candidates", (ROOT / "faros_ng/countries/ng/asset_candidates.csv").exists())

    # 3. Offline presentation outputs agree with the current engine (same run_id and decision).
    from faros_ng.cases import ALL_CASES
    from faros_ng.core.decision import evaluate_case

    index = json.loads((FB / "index.json").read_text())
    for name, fn in ALL_CASES.items():
        r = evaluate_case(fn())
        rec = index.get(name, {})
        ok = rec.get("run_id") == r["run_id"] and rec.get("decision") == r["decision"]
        check(f"fallback {name}", ok, f"{r['decision']} / {r['economics_label']}" if ok
              else "stale: run python -m scripts.build_fallback")

    # 4. Key presentation numbers (must match docs/spe_note.md).
    d01 = evaluate_case(ALL_CASES["D-01 (synthetic)"]())["per_route"]["fuel_gas_substitution"]["economics"]
    check("D-01 fuel-gas NPV 4.8 MUSD", round(d01["npv_musd"], 1) == 4.8, f"{d01['npv_musd']:.2f}")
    check("D-01 break-even 2.30 MMscfd", round(d01["break_even_flow_mmscfd"], 2) == 2.30,
          f"{d01['break_even_flow_mmscfd']:.3f}")
    pub = evaluate_case(ALL_CASES["D-01 (public view)"]())
    check("D-01 public view refuses", pub["decision"] == "economics_blocked", pub["headline"][:60])

    # 5. Optional online checks.
    if online:
        try:
            import requests
            r = requests.head("https://basemaps.cartocdn.com/light_all/0/0/0.png", timeout=5)
            check("map tiles reachable", r.ok, f"HTTP {r.status_code}")
        except Exception as exc:
            check("map tiles reachable", False, f"{exc.__class__.__name__}: use the Offline basemap toggle")
        try:
            import ee
            ee.Initialize(project="loyal-glass25125")
            n = ee.ImageCollection("COPERNICUS/S5P/OFFL/L3_CH4").limit(1).size().getInfo()
            check("Earth Engine", n == 1, "authenticated")
        except Exception as exc:
            check("Earth Engine", False, f"{exc.__class__.__name__}: methane page will use the snapshot")

    # 6. Optional test suite.
    if run_tests:
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:logging"], cwd=ROOT,
                              capture_output=True, text=True)
        last = (proc.stdout.strip().splitlines() or ["no output"])[-1]
        check("test suite", proc.returncode == 0, last)

    width = max(len(n) for n, _, _ in results)
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name.ljust(width)}  {detail}")
    hard = [n for n, ok, _ in results if not ok and n not in ("map tiles reachable", "Earth Engine")]
    soft = [n for n, ok, _ in results if not ok and n in ("map tiles reachable", "Earth Engine")]
    verdict = "NO-GO" if hard else "GO"
    print(f"\n{verdict}" + (f" (degraded: {', '.join(soft)}; offline fallbacks apply)" if soft and not hard else ""))
    return 1 if hard else 0


if __name__ == "__main__":
    raise SystemExit(main())
