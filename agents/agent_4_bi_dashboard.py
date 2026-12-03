"""Agent 4 — BI Dashboard Agent: Interactive Plotly Management Visualizations."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from orchestrator.state import PipelineContext

BATCH_COLORS = {
    "Historical": "#2563EB",
    "New Data": "#10B981",
}


def build_bi_charts(ctx: PipelineContext) -> str:
    """Create interactive Plotly figures for the Management Dashboard."""
    df = ctx.clean_df
    breakdowns = ctx.breakdowns
    schema = ctx.schema_map

    if df.empty or not breakdowns:
        ctx.charts = {}
        return "No data available for BI charts"

    # 1. Monthly Sales & Profit Trend (Historical vs. New Data)
    monthly = breakdowns["monthly"].copy()
    fig_trend = go.Figure()
    for batch_name in ("Historical", "New Data"):
        sub = monthly[monthly["batch_source"] == batch_name]
        if sub.empty:
            continue
        color = BATCH_COLORS.get(batch_name, "#2563EB")
        fig_trend.add_trace(
            go.Scatter(
                x=sub["_month"],
                y=sub["sales"],
                name=f"Sales ({batch_name})",
                mode="lines+markers",
                line=dict(color=color, width=3),
                marker=dict(size=7),
                hovertemplate="%{x|%b %Y}<br>Sales: $%{y:,.0f}<extra></extra>",
            )
        )
        fig_trend.add_trace(
            go.Bar(
                x=sub["_month"],
                y=sub["profit"],
                name=f"Profit ({batch_name})",
                marker_color=color,
                opacity=0.28,
                hovertemplate="%{x|%b %Y}<br>Profit: $%{y:,.0f}<extra></extra>",
            )
        )

    fig_trend.update_layout(
        title="Monthly Revenue & Profit Trajectory (Historical vs. New Data)",
        template="plotly_white",
        barmode="overlay",
        hovermode="x unified",
        height=410,
        legend=dict(orientation="h", yanchor="top", y=-0.16, xanchor="center", x=0.5),
        margin=dict(l=20, r=20, t=55, b=60),
        yaxis_title="USD ($)",
    )

    # 2. Sub-Category / Category Profitability Breakdown
    sub_col = schema.get("sub_category") or "Sub-Category"
    sub_df = breakdowns["sub_category"].sort_values("profit", ascending=True)
    fig_category = px.bar(
        sub_df,
        x="profit",
        y=sub_col,
        color="margin_pct",
        orientation="h",
        color_continuous_scale=["#EF4444", "#F59E0B", "#10B981"],
        title="Profitability & Margin % by Sub-Category",
        labels={"profit": "Total Profit ($)", "margin_pct": "Margin %"},
        template="plotly_white",
        height=390,
    )
    fig_category.update_layout(margin=dict(l=20, r=20, t=55, b=20))

    # 3. Regional Performance Comparison
    reg_col = schema.get("region") or "Region"
    reg_batch = breakdowns["region_batch"]
    fig_region = px.bar(
        reg_batch,
        x=reg_col,
        y="sales",
        color="batch_source",
        barmode="group",
        color_discrete_map=BATCH_COLORS,
        title="Regional Sales Comparison (Historical vs. New Data)",
        labels={"sales": "Total Sales ($)", "batch_source": "Data Batch"},
        template="plotly_white",
        height=370,
    )
    fig_region.update_layout(
        margin=dict(l=20, r=20, t=55, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    # 4. Discount vs. Profit Scatter (sample for UI speed)
    cat_col = schema.get("category") or "Category"
    scatter_df = df if len(df) <= 2500 else df.sample(2500, random_state=42)
    fig_scatter = px.scatter(
        scatter_df,
        x="_discount",
        y="_profit",
        color=cat_col,
        symbol="batch_source",
        opacity=0.68,
        title="Discount Impact on Order Profit (Margin Erosion View)",
        labels={"_discount": "Discount Rate", "_profit": "Order Profit ($)"},
        template="plotly_white",
        height=370,
    )
    fig_scatter.add_hline(y=0, line_dash="dash", line_color="#EF4444", opacity=0.7)
    fig_scatter.update_xaxes(tickformat=".0%")
    fig_scatter.update_layout(margin=dict(l=20, r=20, t=55, b=20))

    ctx.charts = {
        "trend": fig_trend,
        "category": fig_category,
        "region": fig_region,
        "scatter": fig_scatter,
    }
    return f"Generated {len(ctx.charts)} interactive BI charts"
