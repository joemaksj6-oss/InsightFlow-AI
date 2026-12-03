---
name: data-ingestion-cleaning
description: >-
  Use this skill when building the Sample Superstore historical/new datasets,
  Agent 1 (Data Collection from CSV, Excel, SQLite/SQL, and APIs), and Agent 2
  (Data Cleaning, schema auto-detection, and Quality Audit logging).
---

# Data Ingestion & Cleaning Skill (Agents 1 & 2)

## Dataset Strategy (Well-Known + Always Available)

Use the **Sample Superstore Retail Sales** schema (`Order ID`, `Order Date`, `Ship Date`, `Ship Mode`, `Customer ID`, `Customer Name`, `Segment`, `City`, `State`, `Region`, `Category`, `Sub-Category`, `Product Name`, `Sales`, `Quantity`, `Discount`, `Profit`).

1. **Create `data/generate_superstore_data.py`**:
   - Deterministically generate (with fixed `np.random.default_rng(42)`) realistic Superstore datasets so the app deploys anywhere with zero external network fragility:
     - `data/superstore_historical.csv`: ~2,400 orders (`2022-01-01` to `2024-12-31`).
     - `data/superstore_new_batch.csv`: ~600 orders (`2025-01-01` to `2025-06-30`) with shifted trends (stronger Technology growth, deeper Furniture discounting, and 4–6 clear sales/profit anomalies) so new-data analytics visibly shift.
     - `data/superstore_sample.db`: SQLite database containing `historical_orders` and `new_orders_2025` tables.
   - Include a few intentional data quality imperfections (e.g., 5–10 duplicate rows, minor nulls, whitespace) so Agent 2 demonstrates real cleaning!

## Agent 1 (`agents/agent_1_collection.py`)

2. **Support Multi-Source Ingestion**:
   - `load_csv_or_excel(uploaded_file)` -> `pd.read_csv` / `pd.read_excel`.
   - `load_from_sqlite(db_path_or_bytes, query)` -> `sqlite3` read-only `SELECT` execution (reject non-SELECT queries safely).
   - `load_from_api(url)` -> `requests.get(url, timeout=8)` parsing JSON list or `{"data": [...]}` / `{"records": [...]}`.
   - Tag rows with `batch_source`: `"Historical"` for baseline rows and `"New Data"` for newly ingested rows.
   - Support `ingest_mode = "append"` (concatenate historical + new) and `"replace"` (new data becomes primary).

## Agent 2 (`agents/agent_2_cleaning.py`)

3. **Auto-Detect Schema & Clean Data**:
   - Resolve `schema_map` using case-insensitive alias matching (e.g., `Sales`/`Revenue`/`Amount`, `Order Date`/`Date`, `Profit`/`Net Profit`, `Category`, `Region`, `Segment`, `Discount`, `Quantity`).
   - Strip whitespace in string columns, parse currency strings (`$1,234.56` -> `1234.56`), coerce dates (`pd.to_datetime(..., errors="coerce")`), drop exact duplicates, and impute missing numeric values with median and missing categories with `"Unknown"`.
   - Populate `ctx.cleaning_report` with `rows_before`, `rows_after`, `duplicates_removed`, `missing_values_fixed`, `date_min`, `date_max`, and `detected_schema`.
