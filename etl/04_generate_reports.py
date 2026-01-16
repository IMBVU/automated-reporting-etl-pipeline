"""04_generate_reports.py

Creates resume-friendly business outputs from the SQLite warehouse:
- Daily KPI CSV
- Category/Region KPI CSV
- Simple HTML summary report

Usage
  python etl/04_generate_reports.py --db data/processed/inventory.db --outdir reports
"""

from __future__ import annotations

import argparse
import os
import sqlite3

import pandas as pd


def query(conn: sqlite3.Connection, sql: str) -> pd.DataFrame:
    return pd.read_sql_query(sql, conn)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True, help="Path to sqlite db")
    parser.add_argument("--outdir", required=True, help="Reports output directory")
    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)

    conn = sqlite3.connect(args.db)

    daily = query(
        conn,
        """
        SELECT
          d.date as date,
          s.region as region,
          s.store_id as store_id,
          SUM(f.units_sold) as units_sold,
          SUM(f.units_ordered) as units_ordered,
          ROUND(AVG(f.inventory_level), 2) as avg_inventory,
          ROUND(AVG(f.demand_forecast), 2) as avg_forecast,
          ROUND(SUM(f.units_sold * f.price * (1 - f.discount/100.0)), 2) as net_revenue
        FROM fact_inventory f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_store s ON f.store_key = s.store_key
        GROUP BY 1,2,3
        ORDER BY 1,2,3
        """,
    )

    by_cat = query(
        conn,
        """
        SELECT
          d.year as year,
          d.month as month,
          s.region as region,
          p.category as category,
          SUM(f.units_sold) as units_sold,
          ROUND(SUM(f.units_sold * f.price * (1 - f.discount/100.0)), 2) as net_revenue,
          ROUND(AVG(f.discount), 2) as avg_discount,
          ROUND(AVG(f.competitor_pricing), 2) as avg_competitor_price
        FROM fact_inventory f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_store s ON f.store_key = s.store_key
        JOIN dim_product p ON f.product_key = p.product_key
        GROUP BY 1,2,3,4
        ORDER BY 1,2,3,4
        """,
    )

    daily_path = os.path.join(args.outdir, "daily_kpis.csv")
    by_cat_path = os.path.join(args.outdir, "kpis_by_category_region.csv")
    daily.to_csv(daily_path, index=False)
    by_cat.to_csv(by_cat_path, index=False)

    # Simple HTML summary
    summary = {
        "rows_fact": int(query(conn, "SELECT COUNT(*) as n FROM fact_inventory").iloc[0, 0]),
        "date_min": str(query(conn, "SELECT MIN(date) as d FROM dim_date").iloc[0, 0]),
        "date_max": str(query(conn, "SELECT MAX(date) as d FROM dim_date").iloc[0, 0]),
        "stores": int(query(conn, "SELECT COUNT(*) as n FROM dim_store").iloc[0, 0]),
        "products": int(query(conn, "SELECT COUNT(*) as n FROM dim_product").iloc[0, 0]),
        "total_units_sold": float(query(conn, "SELECT SUM(units_sold) as n FROM fact_inventory").iloc[0, 0]),
        "total_net_revenue": float(
            query(
                conn,
                "SELECT SUM(units_sold * price * (1 - discount/100.0)) as r FROM fact_inventory",
            ).iloc[0, 0]
        ),
    }

    html = f"""
    <html>
    <head><meta charset='utf-8'><title>Inventory ETL Report</title></head>
    <body style='font-family: Arial, sans-serif; max-width: 900px; margin: 40px auto;'>
      <h1>Automated Reporting / ETL Pipeline</h1>
      <p><b>Warehouse:</b> {os.path.abspath(args.db)}</p>
      <h2>Run Summary</h2>
      <ul>
        <li><b>Fact rows:</b> {summary['rows_fact']}</li>
        <li><b>Date range:</b> {summary['date_min']} → {summary['date_max']}</li>
        <li><b>Stores:</b> {summary['stores']}</li>
        <li><b>Products:</b> {summary['products']}</li>
        <li><b>Total units sold:</b> {summary['total_units_sold']:.0f}</li>
        <li><b>Total net revenue (est.):</b> {summary['total_net_revenue']:.2f}</li>
      </ul>
      <h2>Outputs</h2>
      <ul>
        <li>daily_kpis.csv</li>
        <li>kpis_by_category_region.csv</li>
      </ul>
    </body>
    </html>
    """

    html_path = os.path.join(args.outdir, "run_report.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Wrote: {daily_path}")
    print(f"Wrote: {by_cat_path}")
    print(f"Wrote: {html_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
