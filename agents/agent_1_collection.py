"""Agent 1 — Data Collection: Multi-source ingestion and batch tagging."""

from __future__ import annotations

import io
import sqlite3
from pathlib import Path
import pandas as pd
import requests

from orchestrator.state import PipelineContext


def load_csv_or_excel(file_obj, filename: str) -> pd.DataFrame:
    """Load an uploaded CSV or Excel file safely into a DataFrame."""
    lower = filename.lower()
    if lower.endswith(".csv"):
        try:
            return pd.read_csv(file_obj)
        except UnicodeDecodeError:
            file_obj.seek(0)
            return pd.read_csv(file_obj, encoding="latin-1")
    if lower.endswith((".xlsx", ".xls")):
        try:
            return pd.read_excel(file_obj)
        except ImportError as exc:
            raise RuntimeError(
                "Excel support requires `openpyxl`. Install it via `pip install openpyxl` or upload a CSV file."
            ) from exc
    raise ValueError(f"Unsupported file format for '{filename}'. Please upload CSV or Excel (.xlsx).")


def load_from_sqlite(db_source: str | Path | bytes, query: str) -> pd.DataFrame:
    """Execute a read-only SELECT query against a SQLite file path or uploaded bytes."""
    cleaned_query = (query or "").strip()
    if not cleaned_query.lower().startswith("select"):
        raise ValueError("Only read-only SELECT queries are permitted for SQLite ingestion.")

    if isinstance(db_source, (bytes, bytearray)):
        temp_conn = sqlite3.connect(":memory:")
        # Write bytes via temp file for cross-platform reliability
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".db", delete=True) as tmp:
            tmp.write(db_source)
            tmp.flush()
            with sqlite3.connect(tmp.name) as conn:
                return pd.read_sql_query(cleaned_query, conn)
        temp_conn.close()

    with sqlite3.connect(str(db_source)) as conn:
        return pd.read_sql_query(cleaned_query, conn)


def load_from_api(url: str, timeout: int = 8) -> pd.DataFrame:
    """Fetch JSON records from a REST API endpoint."""
    resp = requests.get(url.strip(), timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()

    if isinstance(payload, list):
        return pd.DataFrame(payload)
    if isinstance(payload, dict):
        for key in ("data", "records", "results", "items", "orders"):
            if key in payload and isinstance(payload[key], list):
                return pd.DataFrame(payload[key])
        return pd.DataFrame([payload])
    raise ValueError("API response JSON must be a list of objects or contain a 'data'/'records' list.")


def collect_and_merge(ctx: PipelineContext) -> str:
    """Tag historical and new datasets and merge according to ingest_mode."""
    hist = ctx.historical_df.copy()
    hist["batch_source"] = "Historical"

    if ctx.new_df is not None and not ctx.new_df.empty:
        new_part = ctx.new_df.copy()
        new_part["batch_source"] = "New Data"
        if ctx.ingest_mode == "replace":
            combined = new_part
            mode_desc = f"Replaced baseline with {len(new_part):,} New Data rows"
        else:
            combined = pd.concat([hist, new_part], ignore_index=True, sort=False)
            mode_desc = f"Merged {len(hist):,} Historical + {len(new_part):,} New Data rows"
    else:
        combined = hist
        mode_desc = f"Loaded {len(hist):,} Historical baseline rows"

    ctx.raw_combined_df = combined
    return mode_desc
