# InsightFlow AI — Workspace Rules (`AGENTS.md`)

You are building **InsightFlow AI**, a lightweight **Autonomous AI Data Analytics Department** in **Streamlit**.

## Core Architecture Rules

1. **Strict 6-Agent + Main Orchestrator Separation**:
   - Keep `orchestrator/state.py` (`PipelineContext`) and `orchestrator/manager.py` (`MainOrchestrator`) decoupled from UI code.
   - Implement each agent in its own module under `agents/`:
     - `agent_1_collection.py` (Data Collection)
     - `agent_2_cleaning.py` (Data Cleaning)
     - `agent_3_analysis.py` (Data Analysis & Historical-vs-New Deltas)
     - `agent_4_bi_dashboard.py` (BI Dashboard Plotly Charts)
     - `agent_5_advanced.py` (Advanced Analysis: Forecasting, Anomalies, Clustering)
     - `agent_6_insights.py` (Business Insights & Final AI Report)
2. **Historical Baseline + Reactive New Data**:
   - Always initialize on the well-known **Sample Superstore** historical baseline (`data/superstore_historical.csv`).
   - Whenever new data is uploaded/queried/loaded, preserve the historical baseline comparison and recompute all KPIs, deltas, charts, forecasts, anomalies, and the Final AI Report automatically.
3. **Lightweight & Cloud-Deployable**:
   - Use only lightweight dependencies (`streamlit`, `pandas`, `numpy`, `plotly`, `scikit-learn`, `scipy`, `openpyxl`, `requests`). Never add PyTorch, TensorFlow, Spark, or heavy server dependencies.
   - Use `@st.cache_data` for static file loading and keep full pipeline runtime under 3 seconds.
4. **Zero-API-Key Reliability**:
   - Agent 6 must work out of the box with a deterministic, data-driven NLG engine. Optional OpenAI / Google Gemini API keys may enhance narratives when provided, with graceful fallback on errors.
5. **Defensive Data Handling**:
   - Never crash on messy CSVs, currency formatting (`$1,200.50`), missing optional columns, or empty filter selections. Show clear Streamlit warnings and gracefully adapt via schema auto-detection.
