# Automated Reporting / ETL Pipeline (Retail Inventory)

**What this is:** A production-style ETL pipeline built on a real retail inventory dataset. It ingests raw CSV drops, validates and cleans the data, loads a SQLite star-schema warehouse, generates automated reporting outputs, and serves an interactive dashboard.

## Dataset
- Source file included: `data/raw/retail_store_inventory.csv`
- Grain: daily store-product records (inventory, demand, sales, price, discount, seasonality)

## Pipeline Architecture
![Pipeline Diagram](assets/pipeline_diagram.png)

## Folder Structure
- `data/raw` – raw landing files
- `data/staging` – timestamped staged copies + manifest.json
- `data/processed` – cleaned outputs + warehouse DB
- `etl` – 4-step pipeline scripts
- `reports` – automated KPI outputs (CSV + HTML)
- `dash_app` – interactive dashboard (Dash)

## Quickstart

### 1) Create a virtual env (recommended)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2) Run the full pipeline
```bash
bash run_pipeline.sh
```

### 3) View automated outputs
- `reports/run_report.html`
- `reports/daily_kpis.csv`
- `reports/kpis_by_category_region.csv`

### 4) Launch interactive dashboard
```bash
python dash_app/app.py
```
Open: `http://127.0.0.1:8050`

## What the dashboard shows
- Filters: date range, region, category, store
- KPIs: net revenue, units sold, avg inventory, avg discount
- Charts: daily trends, category breakdown, region performance, inventory vs demand

## Run order
1. `etl/01_extract.py`
3. `etl/02_transform.py`
4. `etl/03_load_sqlite.py`
5. `etl/04_generate_reports.py`
6. `dash_app/app.py`

   <img width="809" height="832" alt="Screenshot 2026-01-15 at 10 00 14 PM" src="https://github.com/user-attachments/assets/67dca518-f8cc-4ba2-940b-12ac25451509" />

