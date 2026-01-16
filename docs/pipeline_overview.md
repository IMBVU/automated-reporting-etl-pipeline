# Automated Reporting / ETL Pipeline

This project simulates a production-style data pipeline for retail inventory and demand signals:

1. **Extract**: land raw CSV and copy into a timestamped **staging** area with a manifest.
2. **Transform**: clean, validate, quarantine bad rows, and produce a curated dataset.
3. **Load**: create a SQLite **warehouse** with a small star schema.
4. **Report**: generate recurring KPI outputs (CSV + Markdown).
5. **Serve**: run an interactive Dash dashboard backed by the warehouse.

See `assets/pipeline_diagram.png` for the pipeline visual.
