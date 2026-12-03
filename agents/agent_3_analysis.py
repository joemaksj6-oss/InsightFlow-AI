"""Agent 3 — Data Analysis: Core KPIs, Historical vs. New Data deltas, and breakdowns."""

from __future__ import annotations

import numpy as np
import pandas as pd

from orchestrator.state import PipelineContext


def compute_kpis(df: pd.DataFrame) -> dict[str, float]:
    """Compute standardized financial and operational KPIs for a DataFrame slice."""
    if df.empty:
        return {
            "total_sales": 0.0,
            "total_profit": 0.0,
            "profit_margin_pct": 0.0,
            "total_orders": 0,
            "avg_order_value": 0.0,
            "avg_discount_pct": 0.0,
            "total_units": 0,
        }

    total_sales = float(df["_sales"].sum())
    total_profit = float(df["_profit"].sum())
    total_orders = int(len(df))
    margin_pct = (total_profit / total_sales * 100.0) if total_sales != 0 else 0.0
    aov = total_sales / total_orders if total_orders > 0 else 0.0
    avg_disc = float(df["_discount"].mean() * 100.0)
    total_units = int(df["_quantity"].sum())

    return {
        "total_sales": round(total_sales, 2),
        "total_profit": round(total_profit, 2),
        "profit_margin_pct": round(margin_pct, 2),
        "total_orders": total_orders,
        "avg_order_value": round(aov, 2),
        "avg_discount_pct": round(avg_disc, 2),
        "total_units": total_units,
    }


def compute_deltas(baseline: dict[str, float], current: dict[str, float]) -> dict[str, dict[str, float]]:
    """Compute absolute and percentage deltas comparing current vs. baseline KPIs."""
    deltas: dict[str, dict[str, float]] = {}
    for key, base_val in baseline.items():
        curr_val = current.get(key, 0.0)
        diff = curr_val - base_val
        pct = (diff / abs(base_val) * 100.0) if base_val != 0 else 0.0
        deltas[key] = {
            "baseline": float(base_val),
            "current": float(curr_val),
            "diff": round(float(diff), 2),
            "pct": round(float(pct), 2),
        }
    return deltas


def build_breakdowns(df: pd.DataFrame, schema: dict[str, str | None]) -> dict[str, pd.DataFrame]:
    """Generate aggregated breakdown tables for BI charts and executive insights."""
    if df.empty:
        return {}

    monthly = (
        df.groupby(["_month", "batch_source"], as_index=False)
        .agg(
            sales=("_sales", "sum"),
            profit=("_profit", "sum"),
            orders=("_sales", "count"),
            avg_discount=("_discount", "mean"),
        )
        .sort_values("_month")
    )
    monthly["margin_pct"] = np.where(monthly["sales"] != 0, monthly["profit"] / monthly["sales"] * 100.0, 0.0)

    def _agg_dim(col_name: str) -> pd.DataFrame:
        grp = (
            df.groupby(col_name, as_index=False)
            .agg(
                sales=("_sales", "sum"),
                profit=("_profit", "sum"),
                orders=("_sales", "count"),
                avg_discount=("_discount", "mean"),
            )
            .sort_values("sales", ascending=False)
        )
        grp["margin_pct"] = np.where(grp["sales"] != 0, grp["profit"] / grp["sales"] * 100.0, 0.0)
        return grp

    cat_col = schema.get("category") or "Category"
    sub_col = schema.get("sub_category") or "Sub-Category"
    reg_col = schema.get("region") or "Region"
    seg_col = schema.get("segment") or "Segment"

    region_batch = (
        df.groupby([reg_col, "batch_source"], as_index=False)
        .agg(sales=("_sales", "sum"), profit=("_profit", "sum"), orders=("_sales", "count"))
    )

    category_batch = (
        df.groupby([cat_col, "batch_source"], as_index=False)
        .agg(sales=("_sales", "sum"), profit=("_profit", "sum"), avg_discount=("_discount", "mean"))
    )
    category_batch["margin_pct"] = np.where(
        category_batch["sales"] != 0, category_batch["profit"] / category_batch["sales"] * 100.0, 0.0
    )

    return {
        "monthly": monthly,
        "category": _agg_dim(cat_col),
        "sub_category": _agg_dim(sub_col),
        "region": _agg_dim(reg_col),
        "segment": _agg_dim(seg_col),
        "region_batch": region_batch,
        "category_batch": category_batch,
        "batch_summary": _agg_dim("batch_source"),
    }


def run_core_analysis(ctx: PipelineContext, preserve_baseline: bool = True) -> str:
    """Compute baseline KPIs, current KPIs, deltas, and dimensional breakdowns."""
    df = ctx.clean_df
    if not preserve_baseline or not ctx.baseline_kpis:
        hist_slice = df[df["batch_source"] == "Historical"]
        ctx.baseline_kpis = compute_kpis(hist_slice if not hist_slice.empty else df)

    ctx.current_kpis = compute_kpis(df)
    ctx.delta_kpis = compute_deltas(ctx.baseline_kpis, ctx.current_kpis)
    ctx.breakdowns = build_breakdowns(df, ctx.schema_map)

    sales_delta = ctx.delta_kpis.get("total_sales", {}).get("pct", 0.0)
    return (
        f"Sales ${ctx.current_kpis['total_sales']:,.0f} ({sales_delta:+.1f}% vs. baseline), "
        f"Margin {ctx.current_kpis['profit_margin_pct']:.1f}%"
    )
