"""Shared state contract for the InsightFlow AI 6-agent pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import pandas as pd


@dataclass
class PipelineContext:
    """Mutable context passed through Agents 1–6 by the Main Orchestrator."""

    # Inputs
    historical_df: pd.DataFrame
    new_df: pd.DataFrame | None = None
    ingest_mode: str = "append"  # "append" | "replace"
    source_meta: dict[str, Any] = field(default_factory=dict)
    llm_config: dict[str, Any] = field(default_factory=dict)

    # Agent 1 & 2 Outputs
    raw_combined_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    clean_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    schema_map: dict[str, str | None] = field(default_factory=dict)
    cleaning_report: dict[str, Any] = field(default_factory=dict)

    # Agent 3 Outputs
    baseline_kpis: dict[str, float] = field(default_factory=dict)
    current_kpis: dict[str, float] = field(default_factory=dict)
    delta_kpis: dict[str, dict[str, float]] = field(default_factory=dict)
    breakdowns: dict[str, pd.DataFrame] = field(default_factory=dict)

    # Agent 4 Outputs
    charts: dict[str, Any] = field(default_factory=dict)

    # Agent 5 Outputs
    anomalies_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    forecast_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    segments_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    advanced_summary: dict[str, Any] = field(default_factory=dict)

    # Agent 6 & Orchestrator Outputs
    insights: dict[str, Any] = field(default_factory=dict)
    final_report_md: str = ""
    agent_logs: list[dict[str, Any]] = field(default_factory=list)
