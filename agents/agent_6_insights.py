"""Agent 6 — Business Insights & Final AI Report (Deterministic NLG + Optional LLM)."""

from __future__ import annotations

from datetime import datetime
import json
import requests

from orchestrator.state import PipelineContext


def _build_deterministic_insights(ctx: PipelineContext) -> dict:
    """Generate structured executive insights purely from computed analytics."""
    base = ctx.baseline_kpis
    curr = ctx.current_kpis
    deltas = ctx.delta_kpis
    breakdowns = ctx.breakdowns
    adv = ctx.advanced_summary
    schema = ctx.schema_map

    has_new_data = bool(
        ctx.new_df is not None
        and not ctx.new_df.empty
        and "batch_source" in ctx.clean_df.columns
        and (ctx.clean_df["batch_source"] == "New Data").any()
    )

    sales_delta_pct = deltas.get("total_sales", {}).get("pct", 0.0)
    profit_delta_pct = deltas.get("total_profit", {}).get("pct", 0.0)
    margin_diff_pts = deltas.get("profit_margin_pct", {}).get("diff", 0.0)

    cat_col = schema.get("category") or "Category"
    sub_col = schema.get("sub_category") or "Sub-Category"
    reg_col = schema.get("region") or "Region"

    cat_df = breakdowns.get("category")
    top_cat = cat_df.iloc[0][cat_col] if cat_df is not None and not cat_df.empty else "N/A"
    top_cat_sales = float(cat_df.iloc[0]["sales"]) if cat_df is not None and not cat_df.empty else 0.0

    reg_df = breakdowns.get("region")
    top_reg = reg_df.iloc[0][reg_col] if reg_df is not None and not reg_df.empty else "N/A"
    top_reg_sales = float(reg_df.iloc[0]["sales"]) if reg_df is not None and not reg_df.empty else 0.0

    sub_df = breakdowns.get("sub_category")
    weakest_sub = sub_df.sort_values("profit", ascending=True).iloc[0] if sub_df is not None and not sub_df.empty else None

    if has_new_data:
        new_rows = int((ctx.clean_df["batch_source"] == "New Data").sum())
        exec_summary = (
            f"Integrating **{new_rows:,} New Data records** shifted total revenue from "
            f"**${base.get('total_sales', 0):,.0f}** (Historical Baseline) to "
            f"**${curr.get('total_sales', 0):,.0f}** (**{sales_delta_pct:+.1f}%** cumulative lift), "
            f"while total profit moved **{profit_delta_pct:+.1f}%** to **${curr.get('total_profit', 0):,.0f}**. "
            f"Net profit margin changed by **{margin_diff_pts:+.2f} percentage points** to **{curr.get('profit_margin_pct', 0):.2f}%**."
        )
    else:
        exec_summary = (
            f"Establishing the **Historical Baseline** across **{curr.get('total_orders', 0):,} orders**: "
            f"cumulative sales stand at **${curr.get('total_sales', 0):,.0f}** with **${curr.get('total_profit', 0):,.0f}** "
            f"in net profit (**{curr.get('profit_margin_pct', 0):.2f}%** margin) and an Average Order Value of "
            f"**${curr.get('avg_order_value', 0):,.2f}**. Load new data in the sidebar to inspect live delta shifts."
        )

    drivers = [
        f"**Top Category:** `{top_cat}` leads revenue at **${top_cat_sales:,.0f}**.",
        f"**Top Region:** `{top_reg}` accounts for **${top_reg_sales:,.0f}** in cumulative sales.",
        (
            f"**Forecast Trajectory:** Short-term Ridge seasonal model projects "
            f"**{adv.get('forecast_growth_pct', 0.0):+.1f}%** monthly run-rate shift "
            f"(next month estimate: **${adv.get('next_month_sales', 0.0):,.0f}**)."
        ),
    ]

    risks = []
    if margin_diff_pts < -0.5:
        risks.append(
            f"**Margin Compression Alert:** Overall profit margin slipped by **{margin_diff_pts:.2f} pts** after adding New Data."
        )
    if weakest_sub is not None and float(weakest_sub["profit"]) < 0:
        risks.append(
            f"**Loss-Making Sub-Category:** `{weakest_sub[sub_col]}` generated **${float(weakest_sub['profit']):,.0f}** profit "
            f"at **{float(weakest_sub['avg_discount'])*100:.1f}%** average discount."
        )
    elif weakest_sub is not None:
        risks.append(
            f"**Lowest-Margin Sub-Category:** `{weakest_sub[sub_col]}` trails at **{float(weakest_sub['margin_pct']):.1f}%** margin."
        )

    anomaly_count = adv.get("anomaly_count", 0)
    new_anom = adv.get("new_batch_anomaly_count", 0)
    if anomaly_count > 0:
        risks.append(
            f"**Statistical Outliers Detected:** **{anomaly_count}** anomalous orders flagged "
            f"(**{new_anom}** originating from the New Data batch)."
        )

    if not risks:
        risks.append("No severe margin erosion or high-severity statistical outliers detected in current slice.")

    recommendations = [
        f"**Cap Promotional Discounts:** Enforce a 20% discount ceiling on underperforming lines (especially `{weakest_sub[sub_col] if weakest_sub is not None else 'low-margin items'}`) to recover margin.",
        f"**Scale Winner Allocation:** Increase inventory and marketing budget in `{top_reg}` and `{top_cat}`, which demonstrate the strongest revenue velocity.",
        f"**Audit Flagged Anomalies:** Review the {anomaly_count} flagged outlier transactions in the Advanced Analytics tab to separate enterprise deal spikes from deep-discount losses.",
        "**Target Champion Segments:** Prioritize retention campaigns for the `High-Value Champions` cluster while migrating `Discount-Sensitive` buyers toward bundled pricing.",
    ]

    return {
        "mode": "Deterministic NLG Engine (Zero-API-Key)",
        "executive_summary": exec_summary,
        "drivers": drivers,
        "risks": risks,
        "recommendations": recommendations,
    }


def _try_llm_enhancement(ctx: PipelineContext, fallback_insights: dict) -> dict:
    """Optionally polish executive narrative via OpenAI or Google Gemini REST API."""
    cfg = ctx.llm_config or {}
    provider = cfg.get("provider", "Built-in NLG (Free)")
    api_key = (cfg.get("api_key") or "").strip()

    if not api_key or provider == "Built-in NLG (Free)":
        return fallback_insights

    summary_payload = {
        "baseline_kpis": ctx.baseline_kpis,
        "current_kpis": ctx.current_kpis,
        "delta_kpis": ctx.delta_kpis,
        "advanced_summary": ctx.advanced_summary,
        "top_categories": ctx.breakdowns["category"].head(3).to_dict(orient="records") if "category" in ctx.breakdowns else [],
        "top_regions": ctx.breakdowns["region"].head(4).to_dict(orient="records") if "region" in ctx.breakdowns else [],
    }
    prompt = (
        "You are Agent 6 (Chief Business Strategist) in InsightFlow AI. "
        "Given this aggregated JSON analytics summary (comparing Historical Baseline vs. Current/New Data), "
        "return strict JSON with keys: executive_summary (string), drivers (list of 3 concise bullet strings), "
        "risks (list of 2-3 concise bullet strings), recommendations (list of 3-4 actionable strings). "
        f"Data:\n{json.dumps(summary_payload, default=str)}"
    )

    try:
        if provider == "OpenAI":
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": "gpt-4o-mini",
                    "response_format": {"type": "json_object"},
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                },
                timeout=12,
            )
            resp.raise_for_status()
            parsed = json.loads(resp.json()["choices"][0]["message"]["content"])
            parsed["mode"] = "OpenAI (gpt-4o-mini)"
            return parsed

        if provider == "Google Gemini":
            resp = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}",
                headers={"Content-Type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3},
                },
                timeout=12,
            )
            resp.raise_for_status()
            text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            parsed["mode"] = "Google Gemini (gemini-2.0-flash)"
            return parsed
    except Exception as exc:
        fallback_insights["mode"] = f"Deterministic NLG (LLM fallback: {type(exc).__name__})"
        return fallback_insights

    return fallback_insights


def compile_final_report_md(ctx: PipelineContext) -> str:
    """Assemble the complete Final AI Executive Report in Markdown."""
    ins = ctx.insights
    base = ctx.baseline_kpis
    curr = ctx.current_kpis
    deltas = ctx.delta_kpis
    clean = ctx.cleaning_report

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    drivers_md = "\n".join(f"- {d}" for d in ins.get("drivers", []))
    risks_md = "\n".join(f"- {r}" for r in ins.get("risks", []))
    recs_md = "\n".join(f"{i}. {r}" for i, r in enumerate(ins.get("recommendations", []), start=1))

    return f"""# InsightFlow AI — Final Executive Analytics Report

**Generated:** {generated_at}  
**Narrative Engine:** {ins.get("mode", "Deterministic NLG")}  
**Date Coverage:** {clean.get("date_min", "N/A")} to {clean.get("date_max", "N/A")}  
**Records Processed:** {clean.get("rows_after", 0):,} clean rows ({clean.get("duplicates_removed", 0)} duplicates removed, {clean.get("missing_values_fixed", 0)} nulls fixed)

---

## 1. Executive Summary

{ins.get("executive_summary", "")}

---

## 2. Historical Baseline vs. Current Performance

| KPI Metric | Historical Baseline | Current (Active) | Change (%) |
| :--- | ---: | ---: | ---: |
| **Total Sales** | ${base.get('total_sales', 0):,.2f} | ${curr.get('total_sales', 0):,.2f} | {deltas.get('total_sales', {}).get('pct', 0):+.2f}% |
| **Total Profit** | ${base.get('total_profit', 0):,.2f} | ${curr.get('total_profit', 0):,.2f} | {deltas.get('total_profit', {}).get('pct', 0):+.2f}% |
| **Profit Margin** | {base.get('profit_margin_pct', 0):.2f}% | {curr.get('profit_margin_pct', 0):.2f}% | {deltas.get('profit_margin_pct', {}).get('diff', 0):+.2f} pts |
| **Total Orders** | {base.get('total_orders', 0):,} | {curr.get('total_orders', 0):,} | {deltas.get('total_orders', {}).get('pct', 0):+.2f}% |
| **Avg Order Value** | ${base.get('avg_order_value', 0):,.2f} | ${curr.get('avg_order_value', 0):,.2f} | {deltas.get('avg_order_value', {}).get('pct', 0):+.2f}% |
| **Avg Discount** | {base.get('avg_discount_pct', 0):.2f}% | {curr.get('avg_discount_pct', 0):.2f}% | {deltas.get('avg_discount_pct', {}).get('diff', 0):+.2f} pts |

---

## 3. Key Growth & Performance Drivers

{drivers_md}

---

## 4. Risk & Anomaly Alerts

{risks_md}

---

## 5. Strategic Recommendations

{recs_md}
"""


def generate_business_insights(ctx: PipelineContext) -> str:
    """Run Agent 6 insight synthesis and compile Final AI Report."""
    base_insights = _build_deterministic_insights(ctx)
    ctx.insights = _try_llm_enhancement(ctx, base_insights)
    ctx.final_report_md = compile_final_report_md(ctx)
    return f"Compiled Final AI Report ({ctx.insights.get('mode', 'NLG')})"
