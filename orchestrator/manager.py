"""Main Orchestrator (AI Manager): Coordinates Agents 1–6 and captures telemetry."""

from __future__ import annotations

import time
from typing import Callable
import pandas as pd

from orchestrator.state import PipelineContext
from agents.agent_1_collection import collect_and_merge
from agents.agent_2_cleaning import clean_and_audit
from agents.agent_3_analysis import run_core_analysis
from agents.agent_4_bi_dashboard import build_bi_charts
from agents.agent_5_advanced import run_advanced_analysis
from agents.agent_6_insights import generate_business_insights


class MainOrchestrator:
    """AI Manager coordinating the autonomous 6-agent analytics department."""

    def _run_step(
        self,
        ctx: PipelineContext,
        agent_id: str,
        role: str,
        fn: Callable[[PipelineContext], str],
    ) -> None:
        t0 = time.perf_counter()
        status = "Completed"
        try:
            summary = fn(ctx)
        except Exception as exc:
            status = "Warning"
            summary = f"Handled exception: {exc}"
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        ctx.agent_logs.append(
            {
                "agent": agent_id,
                "role": role,
                "status": status,
                "duration_ms": elapsed_ms,
                "summary": summary,
            }
        )

    def run_pipeline(
        self,
        historical_df: pd.DataFrame,
        new_df: pd.DataFrame | None = None,
        ingest_mode: str = "append",
        source_meta: dict | None = None,
        llm_config: dict | None = None,
    ) -> PipelineContext:
        """Execute the full end-to-end pipeline from ingestion to Final AI Report."""
        ctx = PipelineContext(
            historical_df=historical_df,
            new_df=new_df,
            ingest_mode=ingest_mode,
            source_meta=source_meta or {},
            llm_config=llm_config or {},
        )

        self._run_step(ctx, "Agent 1", "Data Collection", collect_and_merge)
        self._run_step(ctx, "Agent 2", "Data Cleaning", clean_and_audit)
        self._run_step(ctx, "Agent 3", "Data Analysis", lambda c: run_core_analysis(c, preserve_baseline=False))
        self._run_step(ctx, "Agent 4", "BI Dashboard", build_bi_charts)
        self._run_step(ctx, "Agent 5", "Advanced Analysis", run_advanced_analysis)
        self._run_step(ctx, "Agent 6", "Business Insights", generate_business_insights)

        return ctx

    def recompute_filtered_view(self, base_ctx: PipelineContext, filtered_clean_df: pd.DataFrame) -> PipelineContext:
        """Re-run Agents 3–6 on a filtered slice while preserving the historical baseline KPIs."""
        ctx = PipelineContext(
            historical_df=base_ctx.historical_df,
            new_df=base_ctx.new_df,
            ingest_mode=base_ctx.ingest_mode,
            source_meta=base_ctx.source_meta,
            llm_config=base_ctx.llm_config,
            raw_combined_df=base_ctx.raw_combined_df,
            clean_df=filtered_clean_df.copy(),
            schema_map=base_ctx.schema_map,
            cleaning_report=base_ctx.cleaning_report,
            baseline_kpis=base_ctx.baseline_kpis,
            agent_logs=base_ctx.agent_logs[:2],
        )

        self._run_step(ctx, "Agent 3", "Data Analysis", lambda c: run_core_analysis(c, preserve_baseline=True))
        self._run_step(ctx, "Agent 4", "BI Dashboard", build_bi_charts)
        self._run_step(ctx, "Agent 5", "Advanced Analysis", run_advanced_analysis)
        self._run_step(ctx, "Agent 6", "Business Insights", generate_business_insights)

        return ctx
