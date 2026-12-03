---
name: executive-insights-reporting
description: >-
  Use this skill when implementing Agent 6 (Business Insights), the Final AI Report
  generator, and Markdown/HTML/CSV export utilities in InsightFlow AI.
---

# Executive Insights & Reporting Skill (Agent 6)

## Agent 6 — Business Insights (`agents/agent_6_insights.py`)

1. **Dual-Mode Insight Generation**:
   - **Deterministic NLG Engine (Default / Free / Offline)**:
     - Analyze `ctx.delta_kpis`, `ctx.breakdowns`, `ctx.anomalies_df`, and `ctx.forecast_df` to produce structured insights:
       - `executive_summary`: Explicitly contrasts Historical Baseline vs. New Data impact (e.g., revenue lift/drop, margin expansion/compression, forecast trajectory).
       - `key_drivers`: Top performing Region, Category, and fastest-growing segment.
       - `risk_alerts`: High-discount loss clusters, negative-margin sub-categories, and newly detected anomalies.
       - `recommendations`: 3–5 concrete, quantified business actions (e.g., cap Furniture discounts at 15%, expand Technology inventory in top growth region).
   - **Optional LLM Mode (OpenAI / Google Gemini)**:
     - If user supplies an API key in sidebar/env, send **only aggregated summary JSON** (never raw row-level PII) to generate polished executive prose, falling back cleanly to the deterministic NLG engine on any API/network error.

2. **Compile `ctx.final_report_md`**:
   - Format a clean executive Markdown brief containing:
     - Report Metadata (Timestamp, Data Scope, Row Counts)
     - KPI Summary Table (Historical vs. Updated vs. Delta)
     - Key Growth Drivers & Risk Alerts
     - Forecast & Anomaly Highlights
     - Prioritized Action Plan

## Export Helpers (`utils/report_exporter.py`)

3. **Provide One-Click Downloads**:
   - `report_to_markdown(ctx) -> str`
   - `report_to_html(ctx) -> str` (clean styled standalone HTML report ready to print/save as PDF from browser)
   - `dataframe_to_csv_bytes(df) -> bytes`
