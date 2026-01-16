"""Interactive BI-style dashboard for the ETL project.

Runs locally and reads from the SQLite warehouse.

Start:
  pip install -r requirements.txt
  python dash_app/app.py

Then open http://127.0.0.1:8050
"""

from __future__ import annotations

import os
import sqlite3
from datetime import date

import pandas as pd
import plotly.express as px
from dash import Dash, Input, Output, dcc, html

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DB_PATH = os.path.join(PROJECT_ROOT, "data", "processed", "inventory.db")


def read_sql(q: str, params: tuple | None = None) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(q, conn, params=params)
    finally:
        conn.close()


def get_filters() -> dict:
    stores = read_sql("SELECT DISTINCT store_id FROM dim_store ORDER BY store_id")
    categories = read_sql("SELECT DISTINCT category FROM dim_product ORDER BY category")
    regions = read_sql("SELECT DISTINCT region FROM dim_store ORDER BY region")
    d = read_sql("SELECT MIN(date) AS min_date, MAX(date) AS max_date FROM dim_date")
    return {
        "stores": stores["store_id"].tolist(),
        "categories": categories["category"].tolist(),
        "regions": regions["region"].tolist(),
        "min_date": d.loc[0, "min_date"],
        "max_date": d.loc[0, "max_date"],
    }


filters = get_filters()

app = Dash(__name__)
app.title = "Retail Inventory ETL Dashboard"

app.layout = html.Div(
    style={"fontFamily": "Arial", "maxWidth": "1200px", "margin": "20px auto"},
    children=[
        html.H2("Retail Inventory: Automated Reporting / ETL Pipeline"),
        html.Div(
            style={"display": "flex", "gap": "12px", "flexWrap": "wrap"},
            children=[
                html.Div(
                    children=[
                        html.Label("Date Range"),
                        dcc.DatePickerRange(
                            id="date_range",
                            min_date_allowed=filters["min_date"],
                            max_date_allowed=filters["max_date"],
                            start_date=filters["min_date"],
                            end_date=filters["max_date"],
                        ),
                    ]
                ),
                html.Div(
                    children=[
                        html.Label("Region"),
                        dcc.Dropdown(
                            id="region",
                            options=[{"label": r, "value": r} for r in filters["regions"]],
                            value=None,
                            placeholder="All regions",
                            clearable=True,
                        ),
                    ],
                    style={"minWidth": "220px"},
                ),
                html.Div(
                    children=[
                        html.Label("Category"),
                        dcc.Dropdown(
                            id="category",
                            options=[{"label": c, "value": c} for c in filters["categories"]],
                            value=None,
                            placeholder="All categories",
                            clearable=True,
                        ),
                    ],
                    style={"minWidth": "220px"},
                ),
                html.Div(
                    children=[
                        html.Label("Store"),
                        dcc.Dropdown(
                            id="store",
                            options=[{"label": s, "value": s} for s in filters["stores"]],
                            value=None,
                            placeholder="All stores",
                            clearable=True,
                        ),
                    ],
                    style={"minWidth": "200px"},
                ),
            ],
        ),
        html.Hr(),
        html.Div(
            id="kpis",
            style={"display": "grid", "gridTemplateColumns": "repeat(5, 1fr)", "gap": "10px"},
        ),
        html.Div(
            style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "18px", "marginTop": "14px"},
            children=[
                dcc.Graph(id="trend_units_sold"),
                dcc.Graph(id="trend_inventory"),
            ],
        ),
        html.Div(
            style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "18px"},
            children=[
                dcc.Graph(id="by_category"),
                dcc.Graph(id="by_region"),
            ],
        ),
        html.Div(style={"marginTop": "14px"}, children=[
            html.H4("Pipeline Architecture"),
            html.Img(src="/assets/pipeline_diagram.png", style={"width": "100%", "border": "1px solid #ddd", "borderRadius": "8px"}),
        ]),
        html.Div(style={"marginTop": "10px", "color": "#444"}, children=[
            html.Small("Tip: This dashboard is generated from the SQLite warehouse built by the ETL scripts (etl/01-04)."),
        ])
    ],
)


def build_where(start_date: str, end_date: str, region: str | None, category: str | None, store: str | None):
    where = ["d.date BETWEEN ? AND ?"]
    params = [start_date, end_date]
    if region:
        where.append("s.region = ?")
        params.append(region)
    if category:
        where.append("p.category = ?")
        params.append(category)
    if store:
        where.append("s.store_id = ?")
        params.append(store)
    return " AND ".join(where), tuple(params)


@app.callback(
    Output("kpis", "children"),
    Output("trend_units_sold", "figure"),
    Output("trend_inventory", "figure"),
    Output("by_category", "figure"),
    Output("by_region", "figure"),
    Input("date_range", "start_date"),
    Input("date_range", "end_date"),
    Input("region", "value"),
    Input("category", "value"),
    Input("store", "value"),
)
def update(start_date, end_date, region, category, store):
    if not start_date or not end_date:
        start_date = filters["min_date"]
        end_date = filters["max_date"]

    where_sql, params = build_where(start_date, end_date, region, category, store)

    base_join = f"""
        FROM fact_inventory f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_store s ON f.store_key = s.store_key
        JOIN dim_product p ON f.product_key = p.product_key
        WHERE {where_sql}
    """

    kpi = read_sql(
        """
        SELECT
          COUNT(*) AS rows,
          SUM(f.units_sold) AS units_sold,
          AVG(f.inventory_level) AS avg_inventory,
          AVG(f.price) AS avg_price,
          AVG(f.discount) AS avg_discount
        """ + base_join,
        params,
    ).iloc[0]

    def tile(title, value):
        return html.Div(
            style={"padding": "10px", "border": "1px solid #e5e5e5", "borderRadius": "10px"},
            children=[html.Div(title, style={"fontSize": "12px", "color": "#666"}), html.Div(value, style={"fontSize": "22px"})],
        )

    kpis = [
        tile("Rows", f"{int(kpi['rows']):,}"),
        tile("Units Sold", f"{int(kpi['units_sold']):,}"),
        tile("Avg Inventory", f"{kpi['avg_inventory']:.1f}"),
        tile("Avg Price", f"{kpi['avg_price']:.2f}"),
        tile("Avg Discount", f"{kpi['avg_discount']:.2f}"),
    ]

    trend = read_sql(
        """
        SELECT d.date AS date, SUM(f.units_sold) AS units_sold, AVG(f.inventory_level) AS avg_inventory
        """ + base_join + " GROUP BY d.date ORDER BY d.date",
        params,
    )

    fig_units = px.line(trend, x="date", y="units_sold", title="Units Sold Over Time")
    fig_inv = px.line(trend, x="date", y="avg_inventory", title="Average Inventory Level Over Time")

    by_cat = read_sql(
        """
        SELECT p.category AS category, SUM(f.units_sold) AS units_sold
        """ + base_join + " GROUP BY p.category ORDER BY units_sold DESC",
        params,
    )
    fig_cat = px.bar(by_cat, x="category", y="units_sold", title="Units Sold by Category")

    by_reg = read_sql(
        """
        SELECT s.region AS region, SUM(f.units_sold) AS units_sold
        """ + base_join + " GROUP BY s.region ORDER BY units_sold DESC",
        params,
    )
    fig_reg = px.bar(by_reg, x="region", y="units_sold", title="Units Sold by Region")

    return kpis, fig_units, fig_inv, fig_cat, fig_reg


if __name__ == "__main__":
    app.run(debug=False)
