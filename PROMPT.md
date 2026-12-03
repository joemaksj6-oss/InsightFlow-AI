# Antigravity Build Prompt — InsightFlow AI

Copy and paste the prompt below directly into Antigravity after extracting this starter kit into your project workspace:

---

```text
Build the complete **InsightFlow AI — Autonomous AI Data Analytics Department** web application in Python & Streamlit inside this workspace.

First, read the project specifications and follow the workspace skills and rules:
- Read `description.md`, `prd.md`, `implementation.md`, and `AGENTS.md`.
- Use the workspace skills in `.agents/skills/`:
  1. `data-ingestion-cleaning`
  2. `insightflow-orchestrator`
  3. `analytics-bi-engine`
  4. `executive-insights-reporting`
  5. `streamlit-lightweight-deploy`

Core Requirements to Implement:
1. **Well-Known Historical + New Batch Dataset (`data/generate_superstore_data.py`)**:
   - Build a deterministic generator for the **Sample Superstore Retail Sales** dataset creating:
     - `data/superstore_historical.csv` (~2,400 orders, 2022–2024 baseline)
     - `data/superstore_new_batch.csv` (~600 orders, H1 2025 with shifted category growth, margin compression in Furniture, and realistic anomalies)
     - `data/superstore_sample.db` (SQLite database with `historical_orders` and `new_orders_2025` tables)
   - Run the generator so the CSVs and SQLite DB exist in `data/` immediately.

2. **Main Orchestrator & 6-Agent Pipeline**:
   - `orchestrator/state.py`: `PipelineContext` dataclass holding historical/new DataFrames, schema map, cleaning report, baseline vs. current KPIs, delta KPIs, breakdowns, Plotly figures, anomalies, forecasts, customer/order clusters, executive insights, Final AI Report Markdown, and per-agent timing logs.
   - `orchestrator/manager.py`: Main Orchestrator executing Agents 1–6 and recording execution latency (`ms`) and status for each agent.
   - `agents/agent_1_collection.py`: Supports CSV, Excel (`.xlsx`), SQLite/SQL `SELECT` queries, JSON REST API URLs, and 1-click sample new-batch loading. Tags rows as `"Historical"` vs. `"New Data"` and supports `append` vs. `replace` mode.
   - `agents/agent_2_cleaning.py`: Auto-detects schema columns (works for Superstore and arbitrary business CSVs), cleans currency/dates, removes duplicates, imputes missing values, and outputs a Cleaning Audit Log.
   - `agents/agent_3_analysis.py`: Computes `baseline_kpis` (Historical), `current_kpis` (Combined/Filtered), exact `delta_kpis` (`+`/`-` % change), and dimensional breakdowns.
   - `agents/agent_4_bi_dashboard.py`: Builds 4 responsive Plotly charts (`template="plotly_white"`) clearly contrasting Historical vs. New Data periods.
   - `agents/agent_5_advanced.py`: Implements Ridge regression + seasonal 4-month Sales forecast with confidence bounds, Z-score anomaly detection, and K-Means (k=3) customer/order segmentation.
   - `agents/agent_6_insights.py` & `utils/report_exporter.py`: Generates executive summary, drivers, risks, and action recommendations using a built-in zero-cost deterministic NLG engine (with optional OpenAI / Gemini API key support), plus `.md`, `.html`, and `.csv` download exports.

3. **Lightweight Streamlit Management Dashboard (`app.py`, `.streamlit/config.toml`, `requirements.txt`)**:
   - Initializes automatically on `data/superstore_historical.csv`.
   - When new data is uploaded, queried via SQLite, fetched via API, or loaded via the **"Simulate New Quarter Data"** button, all KPIs, delta indicators, BI charts, forecasts, anomalies, and the Final AI Report update dynamically.
   - Include sidebar slicers (`Region`, `Category`, `Segment`, `Batch Source`), an Agent Orchestration Status Strip showing all 6 agents, and 4 clean tabs (`Management Dashboard`, `Advanced Analytics`, `Final AI Report`, `Data Pipeline & Audit`).

4. **Verification**:
   - Install dependencies if needed or verify with the active Python environment.
   - Run `python data/generate_superstore_data.py`.
   - Write and run a smoke test verifying the full 6-agent pipeline both on Historical alone and on Historical + New Data (confirming KPIs, anomalies, forecasts, and report text visibly change).
   - Start `streamlit run app.py --server.headless true` briefly to verify the app launches cleanly with zero errors.
```
