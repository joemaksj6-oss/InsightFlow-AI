# Implementation Plan & Technical Architecture — InsightFlow AI

## 1. Tech Stack (Lightweight & Deployment-Ready)

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend / UI** | `streamlit >= 1.38` | Management Dashboard, Agent Trace UI, File/SQL/API Uploader |
| **Data Processing** | `pandas`, `numpy`, `openpyxl` | Ingestion, cleaning, aggregation, Excel support |
| **Database Connector** | `sqlite3` (stdlib) + `sqlalchemy` | SQL / SQLite query ingestion (zero extra server setup) |
| **Visualizations** | `plotly` | Interactive BI charts with hover tooltips and responsive layout |
| **Advanced Analytics** | `scikit-learn`, `scipy` | Forecasting (Ridge/Linear + seasonal features), K-Means clustering, Z-score anomalies |
| **AI Narratives (Optional)** | `openai` or `google-genai` (optional) + built-in NLG engine | Agent 6 Business Insights & Final Report (works 100% without API key) |

---

## 2. Target Application File Structure

When built, the InsightFlow AI application follows this clean, modular structure:

```text
InsightFlow AI/
├── app.py                              # Main Streamlit Management Dashboard entry point
├── requirements.txt                    # Lightweight Python dependencies
├── README.md                           # Setup & deployment guide
├── description.md                      # Project overview & architecture summary
├── prd.md                              # Product Requirements Document
├── implementation.md                   # Technical implementation blueprint (this file)
├── AGENTS.md                           # Antigravity workspace rules
├── PROMPT.md                           # Ready-to-paste Antigravity build prompt
├── .streamlit/
│   └── config.toml                     # Clean light/dark executive theme & upload limits
├── .agents/
│   └── skills/                         # Antigravity workspace skills
│       ├── insightflow-orchestrator/
│       │   └── SKILL.md
│       ├── data-ingestion-cleaning/
│       │   └── SKILL.md
│       ├── analytics-bi-engine/
│       │   └── SKILL.md
│       ├── executive-insights-reporting/
│       │   └── SKILL.md
│       └── streamlit-lightweight-deploy/
│           └── SKILL.md
├── data/
│   ├── generate_superstore_data.py     # Deterministic generator/splitter for Sample Superstore
│   ├── superstore_historical.csv       # Baseline historical dataset (e.g., 2022–2024)
│   ├── superstore_new_batch.csv        # Sample incremental new data (e.g., Q1–Q2 2025)
│   └── superstore_sample.db            # Pre-populated SQLite DB for SQL ingestion demo
├── orchestrator/
│   ├── __init__.py
│   ├── state.py                        # PipelineContext dataclass (shared state across agents)
│   └── manager.py                      # Main Orchestrator (AI Manager) running Agents 1–6
├── agents/
│   ├── __init__.py
│   ├── agent_1_collection.py           # CSV / Excel / SQLite / API collection + batch tagging
│   ├── agent_2_cleaning.py             # Deduplication, type coercion, imputation, quality audit
│   ├── agent_3_analysis.py             # KPIs, historical vs. new deltas, group aggregations
│   ├── agent_4_bi_dashboard.py         # Plotly figure builders for Management Dashboard
│   ├── agent_5_advanced.py             # Anomaly detection, forecasting, customer clustering
│   └── agent_6_insights.py             # Business insights & Final AI Report (NLG + optional LLM)
└── utils/
    ├── __init__.py
    └── report_exporter.py              # Markdown & HTML report export helpers
```

---

## 3. Data Flow & State Contract (`PipelineContext`)

All agents read from and write to a single structured dataclass `PipelineContext` in `orchestrator/state.py`:

```python
@dataclass
class PipelineContext:
    # Inputs
    historical_df: pd.DataFrame
    new_df: pd.DataFrame | None
    ingest_mode: str                  # "append" | "replace"
    source_meta: dict                 # source type, filename/query, timestamp

    # Agent 1 & 2 Outputs
    raw_combined_df: pd.DataFrame
    clean_df: pd.DataFrame
    schema_map: dict                  # resolved date_col, sales_col, profit_col, category_col, region_col, etc.
    cleaning_report: dict

    # Agent 3 Outputs
    baseline_kpis: dict               # KPIs computed strictly on historical_df
    current_kpis: dict                # KPIs computed on combined clean_df (or filtered view)
    delta_kpis: dict                  # absolute & % deltas (current vs. baseline)
    breakdowns: dict                  # grouped tables by category, region, segment, month

    # Agent 4 Outputs
    charts: dict                      # {"trend": fig, "category": fig, "region": fig, "scatter": fig}

    # Agent 5 Outputs
    anomalies_df: pd.DataFrame
    forecast_df: pd.DataFrame
    segments_df: pd.DataFrame
    advanced_summary: dict

    # Agent 6 & Final Output
    insights: dict                    # summary, drivers, risks, recommendations
    final_report_md: str
    agent_logs: list[dict]            # [{agent, status, duration_ms, summary}]
```

---

## 4. Detailed Agent Implementation Specs

### Main Orchestrator (`orchestrator/manager.py`)
1. Receives `historical_df`, optional `new_df`, `ingest_mode`, and optional `llm_config`.
2. Executes **Stage 1 (Parallelizable Data Prep)**:
   - Calls **Agent 1 (`collect_and_merge`)** -> tags rows with `batch_source = "Historical"` or `"New Data"`.
   - Calls **Agent 2 (`clean_and_audit`)** -> standardizes schema and logs cleaning actions.
   - Calls **Agent 3 (`run_core_analysis`)** -> computes `baseline_kpis`, `current_kpis`, `delta_kpis`, and dimensional breakdowns.
   *(Note: Conceptually Agents 1, 2, 3 form the Data Foundation Tier under the Main Orchestrator; in Python they execute cleanly in deterministic order or via `concurrent.futures` where independent, e.g., computing baseline stats in parallel with new-batch profiling.)*
3. Executes **Stage 2 — Agent 4 (`build_bi_charts`)**: Creates interactive Plotly figures highlighting the boundary between Historical and New Data.
4. Executes **Stage 3 — Agent 5 (`run_advanced_analysis`)**:
   - **Forecasting**: Aggregates monthly sales, fits a Ridge/Linear regression with time index + cyclical month sin/cos features, predicts next 4 months with 95% confidence band.
   - **Anomaly Detection**: Computes monthly & order-level Z-scores on Sales and Profit Margin; flags records where `|z| >= 2.2`.
   - **Customer/Order Clustering**: Scales `[Sales, Profit, Quantity, Discount]` (or customer-level RFM if `Customer ID` exists) and runs `KMeans(n_clusters=3, n_init=10)` to label High-Value, Core, and At-Risk/Discount-Heavy segments.
5. Executes **Stage 4 — Agent 6 (`generate_business_insights`)**:
   - Builds a compact JSON summary of `baseline_kpis`, `current_kpis`, `delta_kpis`, top/bottom categories, anomalies, and forecast direction.
   - If `api_key` is provided (OpenAI / Gemini), calls the LLM to craft executive prose; otherwise runs the built-in deterministic NLG engine.
   - Compiles `final_report_md`.
6. Records execution time (`ms`) and summary badge for every agent into `agent_logs`.

---

## 5. How Historical vs. New Data Reactivity Works

1. **Initial Load (`st.session_state`)**:
   - On first visit, `historical_df` is loaded from `data/superstore_historical.csv`.
   - `new_df` is `None`.
   - Pipeline runs on Historical Data (`delta_kpis` shows `0.0%` baseline state).
2. **When User Supplies New Data** (Upload CSV/Excel, run SQLite query, fetch JSON API, or click *"Simulate New Quarter Data"*):
   - `st.session_state["new_df"]` updates.
   - Orchestrator automatically re-runs the entire pipeline (`Agent 1 -> Agent 6`).
   - **UI Updates Immediately**:
     - KPI cards show updated numbers **with green/red delta arrows** against the Historical Baseline (e.g., `Total Sales: $1.84M (+18.4% vs. Historical)`).
     - Time-series chart splits into **Historical (solid slate/blue)** and **New Data (highlighted emerald/amber)** + **Forecast (dashed)**.
     - Agent 5 anomaly table highlights newly detected outliers from the new batch.
     - Agent 6 Final AI Report explicitly explains *what changed after the new data arrived*.
3. **Interactive Filter Reactivity**:
   - Sidebar filters (`Region`, `Category`, `Segment`, `Batch View: All / Historical / New Data`) filter the cleaned dataset and refresh charts & KPIs instantaneously.

---

## 6. Historical Dataset Generation / Bundling

To guarantee the app runs **100% reliably** offline and on Streamlit Cloud without external download failures:
- Include `data/generate_superstore_data.py` which uses the standard **Sample Superstore** schema (Regions: East, West, Central, South; Categories: Technology, Furniture, Office Supplies; Sub-Categories: Phones, Chairs, Storage, Machines, Tables, Binders, etc.; Segments: Consumer, Corporate, Home Office).
- Pre-generate:
  - `data/superstore_historical.csv` (~2,400 realistic orders spanning `2022-01-01` to `2024-12-31`).
  - `data/superstore_new_batch.csv` (~600 realistic orders spanning `2025-01-01` to `2025-06-30`, featuring noticeable Technology growth, Furniture discount margin compression, and 4–5 clear sales/profit anomalies so Agent 5 & Agent 6 immediately surface meaningful findings when loaded!).
  - `data/superstore_sample.db` (SQLite database containing `historical_orders` and `q1_q2_2025_orders` tables).
- Also support uploading **any** real Kaggle/Tableau `Sample - Superstore.csv` file seamlessly via flexible column alias matching!

---

## 7. Streamlit UI Layout (`app.py`)

1. **Top Header & Control Bar**:
   - App title: `InsightFlow AI — Autonomous Data Analytics Department`
   - Mode badge: `Baseline Only (Historical)` vs. `Live Delta Active (+N New Records)`
   - Quick Actions: `Load Sample New Batch`, `Reset to Historical Baseline`, `Download Final AI Report (.md)`
2. **Sidebar — Data Sources & Orchestrator Controls**:
   - Data Source Selector Tabs/Radio: `Upload CSV / Excel`, `SQLite / SQL Query`, `REST API / JSON`, `Sample Batch Demo`
   - Ingestion Mode: `Append to Historical` / `Replace Baseline`
   - Slicers: `Region`, `Category`, `Segment`, `Batch Filter`
   - Optional AI Narrative Settings: Provider (`Built-in NLG (Free)` / `OpenAI` / `Google Gemini`) + API Key input
3. **Agent Orchestration Pipeline Strip**:
   - Visual status cards/pipeline diagram showing `Main Orchestrator` -> `Agents 1–6` with status checkmarks and execution time (ms).
4. **Main Tabs (Management Dashboard)**:
   - **Tab 1: Management Dashboard (KPIs & BI)** — Delta KPI cards + Agent 4 Plotly charts
   - **Tab 2: Advanced Analytics (ML & Forecasting)** — Agent 5 Forecast chart, Anomaly table, Customer/Order Segments
   - **Tab 3: Final AI Executive Report** — Agent 6 Narrative Brief, Risks, Recommendations + Markdown/HTML Download
   - **Tab 4: Data Engineering & Audit (Agents 1–2)** — Schema mapping, Cleaning Audit Log, Raw vs. Cleaned preview
