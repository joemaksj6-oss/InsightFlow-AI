# InsightFlow AI — Project Description

## What This Project Does

**InsightFlow AI** is a lightweight, autonomous **AI Data Analytics Department** built in **Streamlit** that simulates an end-to-end corporate analytics team. Instead of forcing business users to write SQL, clean messy spreadsheets, build charts, and manually draft executive summaries, InsightFlow AI coordinates **six specialized AI/analytical agents** managed by a central **Main Orchestrator (AI Manager)** to transform raw company data into an interactive **Management Dashboard** and **Final AI Executive Report**.

Crucially, InsightFlow AI is built around a **Historical Baseline + Live Incremental Data** model:
1. It initializes on a **well-known historical dataset** (the **Sample Superstore Retail Sales Dataset**, partitioned into a historical baseline and incremental incoming batches).
2. Whenever you feed **new data** into the application — via CSV upload, Excel upload, SQLite/SQL query, or simulated API/database sync — the Main Orchestrator automatically re-runs the 6-agent pipeline.
3. Every KPI, trend chart, anomaly alert, forecast, customer segment, and executive recommendation **updates dynamically**, comparing the **updated state against the historical baseline** (`Baseline` vs. `Updated` vs. `Delta %`).

---

## System Architecture

```text
                     COMPANY DATA SOURCES
                               |
                CSV / Excel / SQL / APIs / Databases
                               |
                               ▼
                       MAIN ORCHESTRATOR
                         (AI MANAGER)
                               |
       ┌───────────────────────┼───────────────────────┐
       |                       |                       |
       ▼                       ▼                       ▼
    AGENT 1                 AGENT 2                 AGENT 3
Data Collection          Data Cleaning           Data Analysis
       |                       |                       |
       └───────────────────────┼───────────────────────┘
                               |
                               ▼
                            AGENT 4
                      BI DASHBOARD AGENT
                               |
                               ▼
                            AGENT 5
                       ADVANCED ANALYSIS
                               |
                               ▼
                            AGENT 6
                       BUSINESS INSIGHTS
                               |
                               ▼
                        FINAL AI REPORT
                               |
                               ▼
                     MANAGEMENT DASHBOARD
```

---

## What Each Component Does

| Component | Role in the Analytics Department | Concrete Responsibilities |
| :--- | :--- | :--- |
| **Main Orchestrator (AI Manager)** | Pipeline Coordinator | Detects data source changes (Historical vs. Historical + New Data), dispatches Agents 1–6 in sequence/parallel stages, tracks execution status and timing logs, and manages shared pipeline state. |
| **Agent 1 — Data Collection** | Ingestion Specialist | Connects to CSV, Excel (`.xlsx`), SQLite/SQL databases, or JSON/REST API endpoints; validates file schemas; tags rows with `data_batch` (`historical` vs. `new_data`). |
| **Agent 2 — Data Cleaning** | Data Quality Engineer | Removes duplicate records, standardizes dates and numeric types, handles missing values (median/mode imputation), normalizes categorical text, and outputs a **Data Quality Audit Log**. |
| **Agent 3 — Data Analysis** | Core Quantitative Analyst | Computes descriptive statistics, revenue/profit/margin KPIs, period-over-period growth, category & regional breakdowns, and **Historical vs. New Data Delta Metrics**. |
| **Agent 4 — BI Dashboard Agent** | Visual Analytics Designer | Selects and generates interactive Plotly visualizations (time-series trends, regional heatmaps/bars, category profitability matrices, baseline-vs-updated overlay charts). |
| **Agent 5 — Advanced Analysis** | Data Scientist | Runs lightweight ML & statistical diagnostics using `scikit-learn` / `scipy` / `statsmodels`: Z-score/IQR anomaly detection, linear/seasonal short-term forecasting, and RFM/K-Means customer/segment clustering. |
| **Agent 6 — Business Insights** | Strategy & Executive Advisor | Translates statistical outputs, anomalies, and deltas into plain-English executive narratives, risk alerts, and prioritized strategic recommendations (powered by an optional LLM API key with a deterministic rule-based NLG fallback so the app works 100% offline/free too). |
| **Final AI Report & Management Dashboard** | Executive Delivery Layer | Presents a unified Streamlit Management Dashboard with live Agent Pipeline trace, interactive drill-down filters, Delta KPI cards, and a downloadable Markdown/HTML/CSV Executive Report. |

---

## Why This Design Is Ideal for Deployment

- **Lightweight Stack**: Uses `streamlit`, `pandas`, `numpy`, `plotly`, and `scikit-learn` — no heavy PyTorch/TensorFlow models, no Docker/Redis/Celery dependency, and <200 MB memory footprint.
- **Zero-Auth Reliability**: Ships with a well-known historical dataset (**Sample Superstore**) and sample incoming batch files so the deployed app works immediately on first load, while allowing any user to upload new data and watch all analytics shift in real time.
- **Zero-Cost Fallback**: Agent 6 supports OpenAI / Gemini API keys via environment variables or sidebar input, and automatically falls back to a deterministic template-driven NLG engine when no API key is provided.
