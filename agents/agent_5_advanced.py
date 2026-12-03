"""Agent 5 — Advanced Analysis: Forecasting, Anomaly Detection, and Clustering."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.cluster import KMeans
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from orchestrator.state import PipelineContext


def _run_forecast(df: pd.DataFrame, horizon_months: int = 4) -> tuple[pd.DataFrame, dict]:
    """Fit lightweight Ridge + seasonal sin/cos regression on monthly sales."""
    monthly = (
        df.groupby("_month", as_index=False)
        .agg(sales=("_sales", "sum"), profit=("_profit", "sum"))
        .sort_values("_month")
        .reset_index(drop=True)
    )

    if len(monthly) < 3:
        return pd.DataFrame(), {"forecast_growth_pct": 0.0, "next_month_sales": 0.0}

    monthly["t"] = np.arange(len(monthly), dtype=float)
    monthly["m_sin"] = np.sin(2 * np.pi * monthly["_month"].dt.month / 12.0)
    monthly["m_cos"] = np.cos(2 * np.pi * monthly["_month"].dt.month / 12.0)

    X = monthly[["t", "m_sin", "m_cos"]].values
    y = monthly["sales"].values

    model = Ridge(alpha=1.0)
    model.fit(X, y)
    fitted = model.predict(X)
    residual_std = float(np.std(y - fitted)) if len(y) > 3 else float(np.std(y) * 0.15)
    residual_std = max(residual_std, float(np.mean(y)) * 0.05)

    last_month = monthly["_month"].max()
    future_rows = []
    for step in range(1, horizon_months + 1):
        f_month = last_month + pd.DateOffset(months=step)
        t_val = float(len(monthly) - 1 + step)
        m_sin = float(np.sin(2 * np.pi * f_month.month / 12.0))
        m_cos = float(np.cos(2 * np.pi * f_month.month / 12.0))
        pred = max(0.0, float(model.predict([[t_val, m_sin, m_cos]])[0]))
        band = 1.96 * residual_std * (1 + 0.08 * step)
        future_rows.append(
            {
                "_month": f_month,
                "sales": round(pred, 2),
                "lower_ci": round(max(0.0, pred - band), 2),
                "upper_ci": round(pred + band, 2),
                "kind": "Forecast",
            }
        )

    hist_part = monthly[["_month", "sales"]].copy()
    hist_part["lower_ci"] = hist_part["sales"]
    hist_part["upper_ci"] = hist_part["sales"]
    hist_part["kind"] = "Actual"

    forecast_df = pd.concat([hist_part, pd.DataFrame(future_rows)], ignore_index=True)

    recent_avg = float(monthly["sales"].tail(3).mean())
    future_avg = float(np.mean([r["sales"] for r in future_rows]))
    growth_pct = ((future_avg - recent_avg) / recent_avg * 100.0) if recent_avg > 0 else 0.0

    return forecast_df, {
        "forecast_growth_pct": round(growth_pct, 2),
        "next_month_sales": round(future_rows[0]["sales"], 2),
        "projected_avg_monthly_sales": round(future_avg, 2),
    }


def _detect_anomalies(df: pd.DataFrame, schema: dict[str, str | None]) -> pd.DataFrame:
    """Flag order-level statistical anomalies on Sales and Profit Margin via Z-score."""
    if len(df) < 15:
        return pd.DataFrame()

    work = df.copy()
    sales_std = float(work["_sales"].std(ddof=0))
    margin_std = float(work["_margin_pct"].std(ddof=0))

    work["sales_z"] = (work["_sales"] - work["_sales"].mean()) / sales_std if sales_std > 0 else 0.0
    work["margin_z"] = (work["_margin_pct"] - work["_margin_pct"].mean()) / margin_std if margin_std > 0 else 0.0

    mask = (work["sales_z"].abs() >= 2.5) | (work["margin_z"] <= -2.2)
    flagged = work[mask].copy()
    if flagged.empty:
        return pd.DataFrame()

    def _reason(row: pd.Series) -> str:
        reasons = []
        if row["sales_z"] >= 2.5:
            reasons.append(f"High Revenue Spike (z={row['sales_z']:.1f})")
        if row["margin_z"] <= -2.2:
            reasons.append(f"Severe Margin Drop ({row['_margin_pct']:.1f}%)")
        if row["_discount"] >= 0.35 and row["_profit"] < 0:
            reasons.append(f"Heavy Discount Loss ({row['_discount']*100:.0f}% off)")
        return " | ".join(reasons) if reasons else "Statistical Outlier"

    flagged["anomaly_reason"] = flagged.apply(_reason, axis=1)

    order_col = schema.get("order_id")
    cat_col = schema.get("category") or "Category"
    reg_col = schema.get("region") or "Region"

    cols = ["_date", "batch_source", reg_col, cat_col, "_sales", "_profit", "_discount", "anomaly_reason"]
    if order_col and order_col in flagged.columns:
        cols.insert(0, order_col)

    out = flagged[cols].sort_values("_date", ascending=False).head(30).copy()
    out["_date"] = out["_date"].dt.strftime("%Y-%m-%d")
    return out.rename(
        columns={
            "_date": "Date",
            "batch_source": "Batch",
            "_sales": "Sales",
            "_profit": "Profit",
            "_discount": "Discount",
            "anomaly_reason": "Anomaly Reason",
        }
    )


def _cluster_segments(df: pd.DataFrame, schema: dict[str, str | None]) -> pd.DataFrame:
    """Group customers (or orders) into 3 interpretable behavioral clusters via K-Means."""
    if len(df) < 12:
        return pd.DataFrame()

    cust_col = schema.get("customer_id")
    if cust_col and cust_col in df.columns and df[cust_col].nunique() >= 12:
        grouped = (
            df.groupby(cust_col, as_index=False)
            .agg(
                total_sales=("_sales", "sum"),
                total_profit=("_profit", "sum"),
                orders=("_sales", "count"),
                avg_discount=("_discount", "mean"),
            )
        )
    else:
        grouped = df[["_sales", "_profit", "_quantity", "_discount"]].rename(
            columns={
                "_sales": "total_sales",
                "_profit": "total_profit",
                "_quantity": "orders",
                "_discount": "avg_discount",
            }
        ).copy()

    features = grouped[["total_sales", "total_profit", "orders", "avg_discount"]].fillna(0.0)
    scaler = StandardScaler()
    scaled = scaler.fit_transform(features)

    n_clusters = min(3, len(grouped))
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    grouped["cluster_id"] = kmeans.fit_predict(scaled)

    # Rank clusters by average profit to assign deterministic business names
    cluster_rank = (
        grouped.groupby("cluster_id")["total_profit"]
        .mean()
        .sort_values(ascending=False)
        .index.tolist()
    )
    labels_by_rank = ["High-Value Champions", "Core Steady Buyers", "Discount-Sensitive / At-Risk"]
    name_map = {
        cid: labels_by_rank[min(idx, len(labels_by_rank) - 1)]
        for idx, cid in enumerate(cluster_rank)
    }
    grouped["Segment Cluster"] = grouped["cluster_id"].map(name_map)

    summary = (
        grouped.groupby("Segment Cluster", as_index=False)
        .agg(
            entities=("total_sales", "count"),
            avg_sales=("total_sales", "mean"),
            avg_profit=("total_profit", "mean"),
            avg_orders=("orders", "mean"),
            avg_discount_pct=("avg_discount", lambda s: float(s.mean() * 100.0)),
        )
        .sort_values("avg_profit", ascending=False)
    )
    return summary.round(2)


def build_forecast_chart(forecast_df: pd.DataFrame) -> go.Figure | None:
    """Create Plotly visualization for Actual vs. Forecast Sales with confidence band."""
    if forecast_df.empty:
        return None

    actual = forecast_df[forecast_df["kind"] == "Actual"]
    fcst = forecast_df[forecast_df["kind"] == "Forecast"]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=actual["_month"],
            y=actual["sales"],
            name="Actual Monthly Sales",
            mode="lines+markers",
            line=dict(color="#2563EB", width=3),
        )
    )

    if not fcst.empty:
        # Connect last actual point to forecast smoothly
        bridge = pd.concat([actual.tail(1), fcst], ignore_index=True)
        fig.add_trace(
            go.Scatter(
                x=fcst["_month"],
                y=fcst["upper_ci"],
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=fcst["_month"],
                y=fcst["lower_ci"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(245, 158, 11, 0.18)",
                name="95% Confidence Band",
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=bridge["_month"],
                y=bridge["sales"],
                name="Projected Forecast (4M)",
                mode="lines+markers",
                line=dict(color="#F59E0B", width=3, dash="dash"),
                marker=dict(size=8),
            )
        )

    fig.update_layout(
        title="4-Month Revenue Forecast (Ridge + Seasonal Model)",
        template="plotly_white",
        hovermode="x unified",
        height=370,
        yaxis_title="Monthly Sales ($)",
        margin=dict(l=20, r=20, t=55, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def run_advanced_analysis(ctx: PipelineContext) -> str:
    """Execute forecasting, anomaly detection, and clustering on cleaned data."""
    df = ctx.clean_df
    if df.empty:
        ctx.anomalies_df = pd.DataFrame()
        ctx.forecast_df = pd.DataFrame()
        ctx.segments_df = pd.DataFrame()
        ctx.advanced_summary = {}
        return "Skipped advanced analytics (empty dataset)"

    forecast_df, fcst_meta = _run_forecast(df)
    anomalies_df = _detect_anomalies(df, ctx.schema_map)
    segments_df = _cluster_segments(df, ctx.schema_map)

    ctx.forecast_df = forecast_df
    ctx.anomalies_df = anomalies_df
    ctx.segments_df = segments_df

    forecast_fig = build_forecast_chart(forecast_df)
    if forecast_fig is not None:
        ctx.charts["forecast"] = forecast_fig

    new_anomalies = (
        int((anomalies_df["Batch"] == "New Data").sum())
        if not anomalies_df.empty and "Batch" in anomalies_df.columns
        else 0
    )

    ctx.advanced_summary = {
        **fcst_meta,
        "anomaly_count": int(len(anomalies_df)),
        "new_batch_anomaly_count": new_anomalies,
        "cluster_count": int(len(segments_df)),
    }

    return (
        f"Forecast {fcst_meta['forecast_growth_pct']:+.1f}% | "
        f"{len(anomalies_df)} anomalies ({new_anomalies} in New Data) | "
        f"{len(segments_df)} clusters"
    )
