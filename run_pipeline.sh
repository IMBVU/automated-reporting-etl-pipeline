#!/usr/bin/env bash
set -euo pipefail

RAW="data/raw/retail_store_inventory.csv"
STAGING_DIR="data/staging"
OUTDIR="data/processed"
REPORT_DIR="reports"
DB="$OUTDIR/inventory.db"

mkdir -p "$STAGING_DIR" "$OUTDIR" "$REPORT_DIR"

# 1) Extract to staging (creates timestamped folder + manifest)
python etl/01_extract.py --input "$RAW" --staging-dir "$STAGING_DIR" | tee "$REPORT_DIR/last_manifest.json" > /dev/null

# Find the most recent staged folder
LATEST_STAGE=$(ls -1 "$STAGING_DIR" | sort | tail -n 1)
STAGED_CSV="$STAGING_DIR/$LATEST_STAGE/$(basename "$RAW")"

# 2) Transform + data quality
python etl/02_transform.py --staged "$STAGED_CSV" --outdir "$OUTDIR" --report "$REPORT_DIR"

# 3) Load into SQLite warehouse
python etl/03_load_sqlite.py --clean "$OUTDIR/inventory_clean.csv" --db "$DB"

# 4) Generate automated reports
python etl/04_generate_reports.py --db "$DB" --outdir "$REPORT_DIR"

echo "\nPipeline complete. Outputs:"
echo "- Cleaned data: $OUTDIR/inventory_clean.csv"
echo "- SQLite warehouse: $DB"
echo "- Reports: $REPORT_DIR/run_report.html"
