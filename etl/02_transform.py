"""02_transform.py

Transforms staged retail inventory data into an analytics-ready dataset.

Key steps
- Standardize column names
- Parse Date
- Coerce numeric fields
- Basic data quality rules + quarantine bad rows
- Deduplicate (Date, Store ID, Product ID) keeping the last occurrence

Outputs
- processed/inventory_clean.csv
- processed/inventory_quarantine.csv
- reports/data_quality_report.md

Usage
  python etl/02_transform.py --staged <path-to-staged-csv> --outdir data/processed --report reports
"""

from __future__ import annotations

import argparse
import os
import re
from dataclasses import dataclass

import numpy as np
import pandas as pd


EXPECTED_COLS = [
    "Date",
    "Store ID",
    "Product ID",
    "Category",
    "Region",
    "Inventory Level",
    "Units Sold",
    "Units Ordered",
    "Demand Forecast",
    "Price",
    "Discount",
    "Weather Condition",
    "Holiday/Promotion",
    "Competitor Pricing",
    "Seasonality",
]

NUMERIC_COLS = [
    "Inventory Level",
    "Units Sold",
    "Units Ordered",
    "Demand Forecast",
    "Price",
    "Discount",
    "Competitor Pricing",
]

NONNEGATIVE_COLS = [
    "Inventory Level",
    "Units Sold",
    "Units Ordered",
    "Demand Forecast",
    "Price",
    "Discount",
    "Competitor Pricing",
]


def slugify(name: str) -> str:
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9]+", "_", name)
    return name.strip("_")


@dataclass
class DQStats:
    rows_in: int
    rows_out: int
    rows_quarantined: int
    duplicates_removed: int
    missing_required: int


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--staged", required=True, help="Path to staged CSV")
    parser.add_argument("--outdir", required=True, help="Output directory")
    parser.add_argument("--report", required=True, help="Report directory")
    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    os.makedirs(args.report, exist_ok=True)

    df = pd.read_csv(args.staged)
    rows_in = len(df)

    # Standardize: keep original headers but ensure expected columns exist
    missing_cols = [c for c in EXPECTED_COLS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing expected columns: {missing_cols}")

    # Parse date
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    # Coerce numerics
    for c in NUMERIC_COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    # Required fields (for a usable fact record)
    required = ["Date", "Store ID", "Product ID", "Category", "Region"]
    missing_required_mask = df[required].isna().any(axis=1)
    missing_required = int(missing_required_mask.sum())

    # DQ rules
    bad_date_mask = df["Date"].isna()
    bad_nonneg_mask = False
    for c in NONNEGATIVE_COLS:
        bad_nonneg_mask = bad_nonneg_mask | (df[c] < 0)

    # Discount sanity: allow 0-100 as percent OR 0-1 as fraction; otherwise quarantine
    bad_discount_mask = ~(
        df["Discount"].isna() |
        ((df["Discount"] >= 0) & (df["Discount"] <= 1)) |
        ((df["Discount"] >= 0) & (df["Discount"] <= 100))
    )

    quarantine_mask = missing_required_mask | bad_date_mask | bad_nonneg_mask | bad_discount_mask

    quarantine = df.loc[quarantine_mask].copy()
    clean = df.loc[~quarantine_mask].copy()

    # Normalize discount to fraction 0-1
    clean.loc[clean["Discount"] > 1, "Discount"] = clean.loc[clean["Discount"] > 1, "Discount"] / 100.0

    # Deduplicate
    before = len(clean)
    clean.sort_values(["Date"], inplace=True)
    clean = clean.drop_duplicates(subset=["Date", "Store ID", "Product ID"], keep="last")
    duplicates_removed = before - len(clean)

    # Add convenience fields
    clean["year"] = clean["Date"].dt.year
    clean["month"] = clean["Date"].dt.to_period("M").astype(str)
    clean["week"] = clean["Date"].dt.to_period("W").astype(str)

    # Standardized column set for SQL load
    clean.columns = [slugify(c) for c in clean.columns]
    quarantine.columns = [slugify(c) for c in quarantine.columns]

    clean_path = os.path.join(args.outdir, "inventory_clean.csv")
    quarantine_path = os.path.join(args.outdir, "inventory_quarantine.csv")
    clean.to_csv(clean_path, index=False)
    quarantine.to_csv(quarantine_path, index=False)

    stats = DQStats(
        rows_in=rows_in,
        rows_out=len(clean),
        rows_quarantined=len(quarantine),
        duplicates_removed=duplicates_removed,
        missing_required=missing_required,
    )

    report_md = os.path.join(args.report, "data_quality_report.md")
    with open(report_md, "w", encoding="utf-8") as f:
        f.write("# Data Quality Report\n\n")
        f.write(f"Source file: `{os.path.basename(args.staged)}`\n\n")
        f.write("## Row Counts\n")
        f.write(f"- Rows in: **{stats.rows_in:,}**\n")
        f.write(f"- Rows out (clean): **{stats.rows_out:,}**\n")
        f.write(f"- Rows quarantined: **{stats.rows_quarantined:,}**\n")
        f.write(f"- Duplicates removed: **{stats.duplicates_removed:,}**\n\n")
        f.write("## Validation Rules\n")
        f.write("- Required fields: Date, Store ID, Product ID, Category, Region\n")
        f.write("- Date must parse\n")
        f.write("- Numeric fields must be non-negative\n")
        f.write("- Discount normalized to fraction (0–1)\n\n")
        f.write("## Quarantine Preview\n")
        if len(quarantine) == 0:
            f.write("No quarantined rows.\n")
        else:
            f.write(quarantine.head(20).to_markdown(index=False))
            f.write("\n")

    print(f"Wrote clean data: {clean_path}")
    print(f"Wrote quarantine: {quarantine_path}")
    print(f"Wrote report: {report_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
