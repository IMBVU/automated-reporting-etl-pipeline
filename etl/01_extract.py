"""01_extract.py

Simulates a real-world landing -> staging step.

What it does
- Copies the raw CSV into a timestamped staging folder
- Creates a manifest.json with:
  - source path
  - staged path
  - SHA256 hash
  - row count (data rows)

Usage
  python etl/01_extract.py --input data/raw/retail_store_inventory.csv --staging-dir data/staging
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from datetime import datetime


def sha256_file(path: str, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def count_data_rows(csv_path: str) -> int:
    # fast-ish line count; subtract header
    with open(csv_path, "rb") as f:
        n = sum(1 for _ in f)
    return max(0, n - 1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Path to raw CSV")
    parser.add_argument("--staging-dir", required=True, help="Staging directory")
    args = parser.parse_args()

    os.makedirs(args.staging_dir, exist_ok=True)

    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    staged_folder = os.path.join(args.staging_dir, ts)
    os.makedirs(staged_folder, exist_ok=True)

    staged_path = os.path.join(staged_folder, os.path.basename(args.input))
    shutil.copy2(args.input, staged_path)

    manifest = {
        "timestamp_utc": ts,
        "source_path": os.path.abspath(args.input),
        "staged_path": os.path.abspath(staged_path),
        "sha256": sha256_file(staged_path),
        "data_rows": count_data_rows(staged_path),
    }

    with open(os.path.join(staged_folder, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
