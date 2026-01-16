"""03_load_sqlite.py

Loads the cleaned dataset into a SQLite database using a simple star schema:
- dim_date
- dim_store
- dim_product
- fact_inventory

Also creates a daily summary table for reporting:
- agg_daily_store

Usage
  python etl/03_load_sqlite.py --clean data/processed/inventory_clean.csv --db data/processed/inventory.db
"""

from __future__ import annotations

import argparse
import sqlite3

import pandas as pd


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clean", required=True, help="Path to cleaned CSV")
    parser.add_argument("--db", required=True, help="Path to sqlite db output")
    args = parser.parse_args()

    df = pd.read_csv(args.clean, parse_dates=["date"])

    conn = sqlite3.connect(args.db)
    cur = conn.cursor()

    # Dims
    dim_date = (
        df[["date"]]
        .drop_duplicates()
        .assign(
            date_key=lambda x: x["date"].dt.strftime("%Y%m%d").astype(int),
            year=lambda x: x["date"].dt.year,
            month=lambda x: x["date"].dt.month,
            day=lambda x: x["date"].dt.day,
        )
        [["date_key", "date", "year", "month", "day"]]
    )

    dim_store = df[["store_id", "region"]].drop_duplicates().reset_index(drop=True)
    dim_store.insert(0, "store_key", range(1, len(dim_store) + 1))

    dim_product = df[["product_id", "category"]].drop_duplicates().reset_index(drop=True)
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))

    # Fact
    fact = df.merge(dim_store, on=["store_id", "region"], how="left").merge(
        dim_product, on=["product_id", "category"], how="left"
    )
    fact = fact.merge(
        dim_date[["date_key", "date"]], on="date", how="left"
    )

    fact_inventory = fact[[
        "date_key",
        "store_key",
        "product_key",
        "inventory_level",
        "units_sold",
        "units_ordered",
        "demand_forecast",
        "price",
        "discount",
        "competitor_pricing",
        "weather_condition",
        "holiday_promotion",
        "seasonality",
    ]]

    # Write tables
    dim_date.to_sql("dim_date", conn, if_exists="replace", index=False)
    dim_store.to_sql("dim_store", conn, if_exists="replace", index=False)
    dim_product.to_sql("dim_product", conn, if_exists="replace", index=False)
    fact_inventory.to_sql("fact_inventory", conn, if_exists="replace", index=False)

    # Aggregate table for reporting
    agg = (
        fact.merge(dim_date[["date_key", "date"]], on="date_key", how="left")
        .groupby(["date_key", "store_key"], as_index=False)
        .agg(
            sales_units=("units_sold", "sum"),
            orders_units=("units_ordered", "sum"),
            avg_inventory=("inventory_level", "mean"),
            avg_price=("price", "mean"),
            avg_discount=("discount", "mean"),
        )
    )
    agg.to_sql("agg_daily_store", conn, if_exists="replace", index=False)

    # Useful indexes
    cur.execute("CREATE INDEX IF NOT EXISTS idx_fact_date ON fact_inventory(date_key)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_fact_store ON fact_inventory(store_key)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_fact_product ON fact_inventory(product_key)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_agg_date_store ON agg_daily_store(date_key, store_key)")

    conn.commit()
    conn.close()

    print(f"Loaded SQLite DB: {args.db}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
