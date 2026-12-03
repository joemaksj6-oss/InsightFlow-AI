"""Agent 2 — Data Cleaning: Schema auto-detection, normalization, and audit logging."""

from __future__ import annotations

import re
import numpy as np
import pandas as pd

from orchestrator.state import PipelineContext

SCHEMA_ALIASES: dict[str, list[str]] = {
    "order_id": ["order id", "order_id", "invoice", "transaction id", "id"],
    "order_date": ["order date", "order_date", "date", "timestamp", "created_at", "orderdate"],
    "customer_id": ["customer id", "customer_id", "client id", "cust_id"],
    "customer_name": ["customer name", "customer_name", "client", "customer"],
    "segment": ["segment", "customer segment", "tier", "channel"],
    "region": ["region", "area", "territory", "market", "country"],
    "category": ["category", "product category", "department", "line"],
    "sub_category": ["sub-category", "sub_category", "subcategory", "product sub-category", "item_group"],
    "sales": ["sales", "revenue", "amount", "total", "total_sales", "price"],
    "profit": ["profit", "net profit", "net_profit", "margin_amount", "earnings"],
    "quantity": ["quantity", "qty", "units", "count"],
    "discount": ["discount", "discount_rate", "promo_discount"],
}


def detect_schema(df: pd.DataFrame) -> dict[str, str | None]:
    """Auto-detect standard business columns using case-insensitive alias matching."""
    lower_to_actual = {str(col).strip().lower(): str(col) for col in df.columns}
    resolved: dict[str, str | None] = {}

    for canonical, aliases in SCHEMA_ALIASES.items():
        match = None
        for alias in aliases:
            if alias in lower_to_actual:
                match = lower_to_actual[alias]
                break
        resolved[canonical] = match

    # Fallback inference for arbitrary CSVs
    if resolved["order_date"] is None:
        for col in df.columns:
            if col == "batch_source":
                continue
            if "date" in str(col).lower() or "time" in str(col).lower():
                resolved["order_date"] = str(col)
                break

    if resolved["sales"] is None:
        numeric_cols = [
            str(c) for c in df.select_dtypes(include=[np.number]).columns
            if c not in (resolved["quantity"], resolved["discount"], resolved["profit"])
        ]
        if numeric_cols:
            resolved["sales"] = numeric_cols[0]

    return resolved


def _clean_numeric_series(series: pd.Series) -> pd.Series:
    """Coerce currency-formatted strings like '$1,234.50' or '(45.00)' to float."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace(r"^\((.*)\)$", r"-\1", regex=True)
        .str.replace(r"[$,€£%\s]", "", regex=True)
    )
    return pd.to_numeric(cleaned, errors="coerce")


def clean_and_audit(ctx: PipelineContext) -> str:
    """Clean raw_combined_df, normalize columns, and record a Quality Audit Log."""
    df = ctx.raw_combined_df.copy()
    rows_before = len(df)

    # Trim column names
    df.columns = [str(c).strip() for c in df.columns]
    schema = detect_schema(df)

    # Trim whitespace in string columns
    obj_cols = df.select_dtypes(include=["object", "string"]).columns
    for col in obj_cols:
        df[col] = df[col].apply(lambda v: v.strip() if isinstance(v, str) else v)

    # Deduplicate (excluding batch_source difference if exact same order)
    dedup_subset = [c for c in df.columns if c != "batch_source"]
    df = df.drop_duplicates(subset=dedup_subset if dedup_subset else None, keep="last").reset_index(drop=True)
    duplicates_removed = rows_before - len(df)

    missing_fixed = 0

    # Parse date column
    date_col = schema.get("order_date")
    if date_col and date_col in df.columns:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        invalid_dates = int(df[date_col].isna().sum())
        if invalid_dates > 0 and df[date_col].notna().any():
            df[date_col] = df[date_col].fillna(df[date_col].median())
            missing_fixed += invalid_dates
    else:
        # Synthesize sequential dates if dataset has no date column
        df["Order Date"] = pd.date_range(end=pd.Timestamp.today().normalize(), periods=len(df), freq="D")
        schema["order_date"] = "Order Date"
        date_col = "Order Date"

    # Parse numeric columns
    for key, default_val in [("sales", 0.0), ("profit", None), ("quantity", 1.0), ("discount", 0.0)]:
        col = schema.get(key)
        if col and col in df.columns:
            df[col] = _clean_numeric_series(df[col])
            nulls = int(df[col].isna().sum())
            if nulls > 0:
                fill_val = float(df[col].median()) if df[col].notna().any() else (default_val or 0.0)
                df[col] = df[col].fillna(fill_val)
                missing_fixed += nulls

    # Ensure core columns exist with sensible defaults for arbitrary schemas
    if not schema.get("sales"):
        df["Sales"] = 100.0
        schema["sales"] = "Sales"
    if not schema.get("profit"):
        sales_col = schema["sales"]
        df["Profit"] = (df[sales_col] * 0.15).round(2)
        schema["profit"] = "Profit"
    if not schema.get("quantity"):
        df["Quantity"] = 1
        schema["quantity"] = "Quantity"
    if not schema.get("discount"):
        df["Discount"] = 0.0
        schema["discount"] = "Discount"

    # Normalize categorical columns
    for cat_key, fallback_name in [("category", "Category"), ("sub_category", "Sub-Category"), ("region", "Region"), ("segment", "Segment")]:
        col = schema.get(cat_key)
        if col and col in df.columns:
            nulls = int(df[col].isna().sum()) + int((df[col] == "").sum())
            if nulls > 0:
                df[col] = df[col].replace("", np.nan).fillna("Unknown")
                missing_fixed += nulls
        else:
            df[fallback_name] = "General" if cat_key != "region" else "Global"
            schema[cat_key] = fallback_name

    # Standardized helper columns for downstream agents
    df["_date"] = pd.to_datetime(df[date_col])
    df["_month"] = df["_date"].dt.to_period("M").dt.to_timestamp()
    df["_sales"] = df[schema["sales"]].astype(float)
    df["_profit"] = df[schema["profit"]].astype(float)
    df["_quantity"] = df[schema["quantity"]].astype(float)
    df["_discount"] = df[schema["discount"]].astype(float)
    df["_margin_pct"] = np.where(df["_sales"] != 0, (df["_profit"] / df["_sales"]) * 100.0, 0.0)

    df = df.sort_values("_date").reset_index(drop=True)

    ctx.clean_df = df
    ctx.schema_map = schema
    ctx.cleaning_report = {
        "rows_before": rows_before,
        "rows_after": len(df),
        "duplicates_removed": duplicates_removed,
        "missing_values_fixed": missing_fixed,
        "date_min": df["_date"].min().strftime("%Y-%m-%d") if len(df) else "N/A",
        "date_max": df["_date"].max().strftime("%Y-%m-%d") if len(df) else "N/A",
        "detected_schema": schema,
    }
    return f"Cleaned {len(df):,} rows ({duplicates_removed} dups removed, {missing_fixed} nulls fixed)"
