-- SQLite star schema for the Automated Reporting / ETL Pipeline project

CREATE TABLE IF NOT EXISTS dim_date (
  date_key INTEGER PRIMARY KEY,
  date TEXT NOT NULL,
  year INTEGER,
  month INTEGER,
  day INTEGER
);

CREATE TABLE IF NOT EXISTS dim_store (
  store_key INTEGER PRIMARY KEY,
  store_id TEXT NOT NULL,
  region TEXT
);

CREATE TABLE IF NOT EXISTS dim_product (
  product_key INTEGER PRIMARY KEY,
  product_id TEXT NOT NULL,
  category TEXT
);

CREATE TABLE IF NOT EXISTS fact_inventory (
  fact_id INTEGER PRIMARY KEY,
  date_key INTEGER NOT NULL,
  store_key INTEGER NOT NULL,
  product_key INTEGER NOT NULL,
  inventory_level REAL,
  units_sold REAL,
  units_ordered REAL,
  demand_forecast REAL,
  price REAL,
  discount REAL,
  weather_condition TEXT,
  holiday_promotion INTEGER,
  competitor_pricing REAL,
  seasonality TEXT,
  net_revenue REAL,
  FOREIGN KEY(date_key) REFERENCES dim_date(date_key),
  FOREIGN KEY(store_key) REFERENCES dim_store(store_key),
  FOREIGN KEY(product_key) REFERENCES dim_product(product_key)
);

CREATE TABLE IF NOT EXISTS agg_daily_store (
  date_key INTEGER,
  store_key INTEGER,
  region TEXT,
  units_sold REAL,
  net_revenue REAL,
  avg_inventory REAL,
  PRIMARY KEY (date_key, store_key)
);
