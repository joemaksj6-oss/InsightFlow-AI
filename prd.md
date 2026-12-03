# Product Requirements Document (PRD) — InsightFlow AI

**Product Name:** InsightFlow AI — Autonomous AI Data Analytics Department  
**Version:** 1.0  
**Target Platform:** Streamlit (Web App — Local & Streamlit Community Cloud / Render)  
**Target Users:** Business Managers, Founders, Operations Leads, Data Analysts  

---

## 1. Problem Statement

Small and mid-sized teams rarely have a full 6-person analytics department (Data Engineer, Data Quality Analyst, BI Developer, Data Scientist, Business Strategist). Existing BI tools require manual ETL setup and static dashboards that fail to explain *what changed* and *what to do next* when fresh operational data arrives.

**InsightFlow AI** solves this by packaging an autonomous 6-agent analytics workflow into a single lightweight Streamlit application. It establishes a **historical performance baseline** and automatically recalculates all KPIs, visuals, anomalies, forecasts, and executive recommendations the moment **new data** is supplied.

---

## 2. Goals & Non-Goals

### Goals
1. **End-to-End Multi-Agent Pipeline**: Implement a transparent Main Orchestrator coordinating Agents 1–6 with visible step-by-step execution status and logs.
2. **Dynamic Historical vs. New Data Reactivity**:
   - Load a well-known **Historical Baseline Dataset** (**Sample Superstore Retail Sales**) on startup.
   - Allow users to inject **New Data** via:
     - CSV / Excel file upload
     - SQLite database / SQL query input
     - Simulated live API / sample new-quarter batch loader (1-click demo button)
   - Immediately recompute all analytics across the combined dataset and display **Before (Historical)** vs. **After (With New Data)** vs. **Delta (%)**.
3. **Lightweight & Cloud-Deployable**: Fast cold start (<5s), low RAM usage (<300 MB), cached heavy operations (`@st.cache_data`), single-command run (`streamlit run app.py`).
4. **Exportable Final AI Report**: Allow executives to download the generated AI Executive Brief (`.md` / `.html`) and cleaned dataset (`.csv`).

### Non-Goals (Out of Scope for v1.0)
- Heavy distributed task queues (Celery, Airflow, Spark)
- User authentication / multi-tenant RBAC databases
- Deep learning / GPU-dependent training pipelines
- Real-time sub-second Kafka streaming

---

## 3. Dataset Specification

### Primary Well-Known Dataset: **Sample Superstore Sales Dataset**
- **Why Superstore?** Widely recognized retail/B2B/B2C analytics benchmark containing orders, customers, regions, product categories, discounts, sales, quantities, and profit.
- **Availability Strategy (Zero-Failure Deployment):**
  - Bundled lightweight historical baseline (`data/superstore_historical.csv`, e.g., Years 1–3 / ~75% of orders) and sample incoming new batch (`data/superstore_new_batch.csv`, e.g., latest year / ~25% of orders with realistic growth, margin shift, and injected anomalies for clear demonstration).
  - Optional loader to fetch the canonical public Superstore CSV if desired, with automatic fallback to the local dataset.
- **Core Schema:**
  - `Order ID` (str), `Order Date` (date), `Ship Date` (date), `Ship Mode` (str)
  - `Customer ID` (str), `Customer Name` (str), `Segment` (Consumer / Corporate / Home Office)
  - `City` (str), `State` (str), `Region` (East / West / Central / South)
  - `Category` (Furniture / Office Supplies / Technology), `Sub-Category` (str), `Product Name` (str)
  - `Sales` (float), `Quantity` (int), `Discount` (float), `Profit` (float)

### Custom Schema Support
When a user uploads an arbitrary CSV/Excel/SQL table (even outside the Superstore schema), Agent 1 & Agent 2 auto-detect:
- Date/time columns
- Numeric measure columns (Revenue/Sales, Profit/Cost, Quantity)
- Categorical dimension columns (Region, Category, Segment, Channel)
so the pipeline adapts gracefully to custom business data too.

---

## 4. Functional Requirements

### FR-1: Company Data Sources & Ingestion (Agent 1 — Data Collection)
- Support uploading `.csv` and `.xlsx` files as **New Data**.
- Support querying a local/uploaded `.db`/`.sqlite` SQLite database via SQL `SELECT` query.
- Support fetching JSON records from a REST API URL (or built-in simulated API endpoint payload).
- Provide a **"Load Sample New Quarter Batch"** button so reviewers can test historical-vs-new reactive analytics in one click.
- Provide **"Append to Historical"** vs. **"Replace Dataset"** mode toggle (default: **Append to Historical** so historical baseline comparison is preserved).

### FR-2: Automated Data Cleaning & Quality Audit (Agent 2 — Data Cleaning)
- Parse and standardize date columns.
- Deduplicate exact duplicate rows and duplicate `Order ID + Product Name` entries if flagged.
- Impute missing numeric values (median) and categorical values (`"Unknown"` or mode).
- Coerce currency strings (e.g., `"$1,234.50"`) to floats.
- Produce a structured **Cleaning Report**: rows ingested, duplicates removed, nulls fixed, date range, and schema status.

### FR-3: Core Data Analysis & Baseline Delta Engine (Agent 3 — Data Analysis)
- Calculate overall KPIs: Total Sales, Total Profit, Profit Margin (%), Total Orders, Average Order Value (AOV), Average Discount (%).
- Compare **Historical Baseline** vs. **Combined (Historical + New Data)** and output exact deltas (`+14.2%`, `-1.8 pts margin`, etc.).
- Generate top/bottom performers across Region, Category, Sub-Category, and Customer Segment.

### FR-4: BI Dashboard Visualizations (Agent 4 — BI Dashboard Agent)
- Render interactive Plotly charts:
  1. **Monthly Sales & Profit Trend** (visually distinguishing Historical vs. New Data period with shaded marker/vertical line).
  2. **Category & Sub-Category Profitability Breakdown** (Bar / Treemap).
  3. **Regional Performance Comparison** (Historical vs. Updated grouped bar).
  4. **Discount vs. Profit Scatter** (highlighting margin erosion).

### FR-5: Advanced Analysis (Agent 5 — Advanced Analysis)
- **Anomaly Detection**: Flag statistical outliers in daily/monthly revenue or order-level profit margins using Z-score (`|z| > 2.5`) or IQR.
- **Short-Term Forecasting**: Project next 3–6 periods of Sales using lightweight linear/seasonal regression (`scikit-learn` / `numpy`), recalculating dynamically when new data shifts the trend.
- **Customer / Segment Clustering**: Lightweight K-Means (3–4 clusters) on RFM or Sales/Profit/Frequency metrics.

### FR-6: Business Insights & Final AI Report (Agent 6 — Business Insights)
- Synthesize findings from Agents 2–5 into:
  - **Executive Summary** (what changed since new data arrived)
  - **Key Drivers** (top growth & drag categories/regions)
  - **Risk & Anomaly Alerts** (margin drops, high-discount losses, outlier days)
  - **Actionable Recommendations** (3–5 prioritized business actions)
- Dual Mode:
  - **LLM Mode**: If user provides an OpenAI or Gemini API key, generate rich narrative insights via API using summarized metrics (never sending raw PII/large tables).
  - **Offline / Free Deterministic Mode**: Built-in rule-based NLG engine produces crisp, data-backed executive insights with zero API cost.

### FR-7: Management Dashboard & Export
- **Agent Orchestration Status Bar**: Visual flow showing Main Orchestrator + Agents 1–6 status (`Completed`, duration in ms, key output badge).
- **Interactive Slicers**: Filter by Date Range, Region, Category, Segment, and Data Batch (`All`, `Historical Only`, `New Data Only`).
- **Download Center**: Download Final AI Report (`.md` / `.html`) and Cleaned Combined Dataset (`.csv`).

---

## 5. Non-Functional Requirements

- **Performance**: Full 6-agent pipeline execution on ~10,000–25,000 rows must complete in **< 3 seconds**.
- **Deployability**: Compatible with Python 3.10–3.12, zero system-level OS package dependencies, deployable via `requirements.txt` on Streamlit Community Cloud.
- **Resilience**: Malformed CSVs or missing optional columns must show clear user-friendly warnings rather than crashing the Streamlit app.
- **Modularity**: Each agent lives in its own module (`agents/agent_1_collection.py` ... `agents/agent_6_insights.py`) coordinated by `orchestrator/manager.py`.

---

## 6. Success Metrics

1. First-time user opens deployed app and sees complete Historical Management Dashboard in < 5 seconds.
2. User uploads/loads new data and sees KPIs, charts, forecasts, anomalies, and Final AI Report visibly update within 3 seconds.
3. Zero crashes across CSV, Excel, SQLite, and simulated API ingestion paths.
