"""Download the World Bank 2026 site-level workbook and verify its checksum.

Author: Oduduabasi Uwah (FAROS-NG)
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from faros_ng.data.adapters import worldbank as wb  # noqa: E402


def main() -> None:
    dest = wb.RAW_DIR / wb.SITE_FILE
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        print("downloading", wb.SITE_URL)
        urllib.request.urlretrieve(wb.SITE_URL, dest)
    got = hashlib.sha256(dest.read_bytes()).hexdigest()
    if got != wb.SITE_SHA256:
        raise SystemExit(f"checksum mismatch: {got} (expected {wb.SITE_SHA256}). The release may have been revised.")
    print("ok", dest.name, got)


if __name__ == "__main__":
    main()
