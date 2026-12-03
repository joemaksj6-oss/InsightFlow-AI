---
name: analytics-bi-engine
description: >-
  Use this skill when implementing Agent 3 (KPIs and Historical vs. New Data deltas),
  Agent 4 (Plotly Management BI charts), and Agent 5 (forecasting, anomaly detection,
  and customer/order clustering) in InsightFlow AI.
---

# Analytics, BI & Advanced ML Engine Skill (Agents 3, 4 & 5)

## Agent 3 — Data Analysis (`agents/agent_3_analysis.py`)

1. **Compute Baseline vs. Current KPIs**:
   - Compute KPIs cleanly on `historical` rows (`baseline_kpis`) and on the active combined dataset (`current_kpis`):
     - `total_sales`, `total_profit`, `profit_margin_pct`, `total_orders`, `avg_order_value`, `avg_discount_pct`.
   - Compute `delta_kpis`: absolute difference and percentage change (`((current - baseline) / abs(baseline)) * 100`, safe against zero division).
   - Generate grouped summary tables in `ctx.breakdowns` by `Month`, `Category`, `Sub-Category`, `Region`, `Segment`, and `batch_source`.

## Agent 4 — BI Dashboard Agent (`agents/agent_4_bi_dashboard.py`)

2. **Build Interactive Plotly Charts**:
   - Use cohesive executive color palette (`#2563EB` Historical, `#10B981` New Data, `#F59E0B` Forecast, `#EF4444` Negative/Risk).
   - Create 4 lightweight, responsive charts (`template="plotly_white"`):
     1. **Sales & Profit Time Series**: Monthly line/area chart clearly distinguishing `Historical` vs. `New Data` periods.
     2. **Category & Sub-Category Profitability**: Horizontal bar chart sorted by Profit/Sales, colored by Margin %.
     3. **Regional Comparison**: Grouped bar comparing `Historical` vs. `New Data` (or Period share) across Regions.
     4. **Discount vs. Profit Scatter**: Sampled if >3,000 points for speed, showing discount thresholds where profit turns negative.

## Agent 5 — Advanced Analysis (`agents/agent_5_advanced.py`)

3. **Run Lightweight ML & Statistical Diagnostics**:
   - **Short-Term Forecast**: Aggregate monthly sales; fit `sklearn.linear_model.Ridge(alpha=1.0)` on `[time_idx, sin(2*pi*month/12), cos(2*pi*month/12)]`; forecast next 4 months with ±1.96 residual std confidence bounds.
   - **Anomaly Detection**: Compute Z-score on daily/monthly Sales and order-level Profit Margin; flag rows with `|z| >= 2.2` into `ctx.anomalies_df` with human-readable `anomaly_reason`.
   - **Clustering / Segmentation**: Aggregate by `Customer ID` (if present, else order-level) on `[Sales, Profit, Quantity, Discount]`, standardize with `StandardScaler`, fit `KMeans(n_clusters=3, random_state=42, n_init=10)`, and map clusters to interpretable business labels (`High-Value Loyal`, `Core Volume`, `Discount-Sensitive / At-Risk`).
