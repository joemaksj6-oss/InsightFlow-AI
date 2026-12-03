---
name: streamlit-lightweight-deploy
description: >-
  Use this skill when building the Streamlit Management Dashboard (app.py),
  theme configuration (.streamlit/config.toml), requirements.txt, and deployment
  readiness verification for InsightFlow AI.
---

# Lightweight Streamlit UI & Deployment Skill

## Build `app.py` & Deployment Config

1. **Create `.streamlit/config.toml`**:
   - Set clean executive styling (`primaryColor = "#2563EB"`, `backgroundColor = "#F8FAFC"`, `secondaryBackgroundColor = "#FFFFFF"`, `textColor = "#0F172A"`), `maxUploadSize = 50`, and `gatherUsageStats = false`.
2. **Write Minimal `requirements.txt`**:
   - Pin lightweight ranges only: `streamlit>=1.38.0`, `pandas>=2.2.0`, `numpy>=1.26.0`, `plotly>=5.22.0`, `scikit-learn>=1.5.0`, `scipy>=1.13.0`, `openpyxl>=3.1.0`, `requests>=2.32.0`.
   - Keep optional LLM SDKs (`openai`, `google-genai`) either lightweight or invoked via REST/optional try-import so install remains fast.
3. **Design `app.py` Layout**:
   - `st.set_page_config(page_title="InsightFlow AI", page_icon="📊", layout="wide")`.
   - Initialize `st.session_state` on startup with `superstore_historical.csv` (using `@st.cache_data`).
   - **Sidebar**:
     - Data Ingestion Panel (`Upload CSV/Excel`, `SQLite / SQL Query`, `REST API URL`, `Load Sample New Quarter Batch` button, `Reset to Historical` button).
     - Mode toggle: `Append to Historical` vs. `Replace Dataset`.
     - Slicers: `Region`, `Category`, `Segment`, `Batch Source`.
     - Optional AI Provider & API Key input (`type="password"`).
   - **Main Area**:
     - Top Status Banner showing whether viewing `Historical Baseline` or `Historical + New Data (Delta Active)`.
     - **Agent Orchestration Strip**: 6 compact status columns showing Main Orchestrator + Agents 1–6 completion & latency (`ms`).
     - **4 Dashboard Tabs**:
       1. `📊 Management Dashboard` (Delta KPI cards + Agent 4 Plotly charts)
       2. `🔮 Advanced Analytics` (Agent 5 Forecast, Anomalies, Clusters)
       3. `📝 Final AI Report` (Agent 6 Narrative + Download MD/HTML/CSV)
       4. `🛠️ Data Pipeline & Audit` (Agent 1–2 Schema, Cleaning Report, Data Preview)
4. **Verify Before Finishing**:
   - Generate datasets via `python data/generate_superstore_data.py`.
   - Run `python -m py_compile` or `pytest` smoke test on orchestrator + all 6 agents.
   - Start Streamlit briefly (`streamlit run app.py --server.headless true`) and confirm it boots cleanly with zero import or runtime errors.
