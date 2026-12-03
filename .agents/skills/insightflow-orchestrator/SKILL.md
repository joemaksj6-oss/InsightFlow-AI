---
name: insightflow-orchestrator
description: >-
  Use this skill when designing or implementing the Main Orchestrator (AI Manager)
  and shared PipelineContext state contract that coordinates Agents 1 through 6 in
  InsightFlow AI.
---

# InsightFlow Main Orchestrator Skill

Use this skill to implement `orchestrator/state.py` and `orchestrator/manager.py` so that the 6-agent analytics department executes deterministically, tracks per-agent timings, and reacts dynamically whenever new data arrives.

## Architecture Flow

```text
Company Data Sources -> Main Orchestrator (AI Manager)
  ├─> Agent 1: Data Collection
  ├─> Agent 2: Data Cleaning
  └─> Agent 3: Data Analysis (Baseline vs. Current Deltas)
        └─> Agent 4: BI Dashboard Agent (Plotly Figures)
              └─> Agent 5: Advanced Analysis (Forecast, Anomalies, Segments)
                    └─> Agent 6: Business Insights & Final AI Report
```

## Implementation Steps

1. **Define `PipelineContext` in `orchestrator/state.py`**:
   - Use Python `@dataclass` holding:
     - Inputs: `historical_df`, `new_df`, `ingest_mode` (`"append"` or `"replace"`), `source_meta`, `llm_config`.
     - Prep outputs: `raw_combined_df`, `clean_df`, `schema_map`, `cleaning_report`.
     - Analysis outputs: `baseline_kpis`, `current_kpis`, `delta_kpis`, `breakdowns`.
     - BI outputs: `charts` (`dict[str, plotly.graph_objects.Figure]`).
     - Advanced outputs: `anomalies_df`, `forecast_df`, `segments_df`, `advanced_summary`.
     - Report outputs: `insights`, `final_report_md`, `agent_logs`.
2. **Implement `run_pipeline(...)` in `orchestrator/manager.py`**:
   - Wrap each agent call in a lightweight timer (`time.perf_counter()`) and append a structured log entry `{ "agent": name, "role": role, "status": "Completed" | "Warning", "duration_ms": float, "summary": str }` to `ctx.agent_logs`.
   - Pass `ctx` sequentially through Agents 1 → 6, ensuring `ctx.baseline_kpis` is always preserved when `ingest_mode == "append"` so the Management Dashboard can show exact deltas caused by the new data.
   - Add a helper `recompute_filtered_view(ctx, filtered_df)` if sidebar slicers narrow the dataset, updating KPIs and charts without re-running file ingestion.
3. **Verify**:
   - Run a quick Python smoke test invoking `run_pipeline` on `superstore_historical.csv` alone, and again with `superstore_new_batch.csv`, confirming `len(ctx.agent_logs) == 6` and `ctx.delta_kpis` changes on new data.
