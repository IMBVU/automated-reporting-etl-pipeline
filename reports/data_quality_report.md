# Data Quality Report

Source file: `retail_store_inventory.csv`

## Row Counts
- Rows in: **73,100**
- Rows out (clean): **72,427**
- Rows quarantined: **673**
- Duplicates removed: **0**

## Validation Rules
- Required fields: Date, Store ID, Product ID, Category, Region
- Date must parse
- Numeric fields must be non-negative
- Discount normalized to fraction (0–1)

## Quarantine Preview
