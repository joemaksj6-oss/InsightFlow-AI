"""InsightFlow AI — Autonomous AI Data Analytics Department (Streamlit App)."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import streamlit as st

from data.generate_superstore_data import generate_all
from orchestrator.manager import MainOrchestrator
from agents.agent_1_collection import load_csv_or_excel, load_from_sqlite, load_from_api
from utils.report_exporter import report_to_markdown, report_to_html, dataframe_to_csv_bytes

DATA_DIR = Path(__file__).resolve().parent / "data"
HIST_CSV = DATA_DIR / "superstore_historical.csv"
NEW_CSV = DATA_DIR / "superstore_new_batch.csv"
SAMPLE_DB = DATA_DIR / "superstore_sample.db"

st.set_page_config(
    page_title="InsightFlow AI | Autonomous Data Analytics Department",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Subtle executive styling
st.markdown(
    """
    <style>
    .agent-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 10px 12px;
        min-height: 92px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .agent-title { font-weight: 700; font-size: 0.85rem; color: #1E3A8A; margin-bottom: 2px; }
    .agent-role { font-size: 0.78rem; color: #475569; margin-bottom: 6px; }
    .agent-meta { font-size: 0.74rem; color: #059669; font-weight: 600; }
    [data-testid="stMetricValue"] { font-size: 1.55rem !important; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_historical_baseline() -> pd.DataFrame:
    """Load the Sample Superstore historical baseline, generating it if missing."""
    if not HIST_CSV.exists() or not NEW_CSV.exists() or not SAMPLE_DB.exists():
        generate_all(DATA_DIR)
    return pd.read_csv(HIST_CSV)


@st.cache_data(show_spinner=False)
def load_sample_new_batch() -> pd.DataFrame:
    """Load the pre-built H1 2025 new orders batch."""
    if not NEW_CSV.exists():
        generate_all(DATA_DIR)
    return pd.read_csv(NEW_CSV)


def init_session_state() -> None:
    if "new_df" not in st.session_state:
        st.session_state["new_df"] = None
    if "ingest_mode" not in st.session_state:
        st.session_state["ingest_mode"] = "append"
    if "source_meta" not in st.session_state:
        st.session_state["source_meta"] = {"type": "Historical Baseline", "label": "superstore_historical.csv"}


def render_sidebar() -> tuple[str, str]:
    """Render sidebar data source connectors, slicers, and AI settings."""
    st.sidebar.title("🔌 Company Data Sources")
    st.sidebar.caption("Feed new data to watch all 6 agents dynamically update analytics.")

    col_btn1, col_btn2 = st.sidebar.columns(2)
    if col_btn1.button("⚡ Load New Batch", use_container_width=True, help="Load H1 2025 Superstore orders"):
        st.session_state["new_df"] = load_sample_new_batch()
        st.session_state["source_meta"] = {"type": "Sample Batch", "label": "superstore_new_batch.csv (H1 2025)"}
        st.rerun()

    if col_btn2.button("↺ Reset Baseline", use_container_width=True, help="Revert to Historical Baseline only"):
        st.session_state["new_df"] = None
        st.session_state["source_meta"] = {"type": "Historical Baseline", "label": "superstore_historical.csv"}
        st.rerun()

    ingest_mode_label = st.sidebar.radio(
        "Ingestion Mode",
        options=["Append to Historical", "Replace Baseline"],
        index=0 if st.session_state["ingest_mode"] == "append" else 1,
        horizontal=True,
    )
    st.session_state["ingest_mode"] = "append" if ingest_mode_label == "Append to Historical" else "replace"

    source_tab = st.sidebar.selectbox(
        "Connect New Data Via",
        options=["Upload CSV / Excel", "SQLite / SQL Query", "REST API (JSON)"],
    )

    if source_tab == "Upload CSV / Excel":
        uploaded = st.sidebar.file_uploader("Upload New Data (.csv / .xlsx)", type=["csv", "xlsx", "xls"])
        if uploaded is not None:
            if st.sidebar.button("Ingest Uploaded File", type="primary", use_container_width=True):
                try:
                    df_up = load_csv_or_excel(uploaded, uploaded.name)
                    st.session_state["new_df"] = df_up
                    st.session_state["source_meta"] = {"type": "File Upload", "label": uploaded.name}
                    st.rerun()
                except Exception as exc:
                    st.sidebar.error(f"Upload failed: {exc}")

    elif source_tab == "SQLite / SQL Query":
        db_upload = st.sidebar.file_uploader("Optional SQLite DB (.db / .sqlite)", type=["db", "sqlite"])
        default_sql = "SELECT * FROM new_orders_2025"
        sql_query = st.sidebar.text_area("SQL SELECT Query", value=default_sql, height=80)
        if st.sidebar.button("Run SQL Query", type="primary", use_container_width=True):
            try:
                db_src = db_upload.getvalue() if db_upload is not None else SAMPLE_DB
                df_sql = load_from_sqlite(db_src, sql_query)
                st.session_state["new_df"] = df_sql
                st.session_state["source_meta"] = {
                    "type": "SQLite Query",
                    "label": db_upload.name if db_upload else "superstore_sample.db",
                }
                st.rerun()
            except Exception as exc:
                st.sidebar.error(f"SQL query failed: {exc}")

    elif source_tab == "REST API (JSON)":
        api_url = st.sidebar.text_input("JSON Endpoint URL", placeholder="https://api.example.com/orders")
        if st.sidebar.button("Fetch API Records", type="primary", use_container_width=True):
            if not api_url.strip():
                st.sidebar.warning("Enter a valid REST API URL.")
            else:
                try:
                    df_api = load_from_api(api_url)
                    st.session_state["new_df"] = df_api
                    st.session_state["source_meta"] = {"type": "REST API", "label": api_url.strip()}
                    st.rerun()
                except Exception as exc:
                    st.sidebar.error(f"API fetch failed: {exc}")

    st.sidebar.divider()
    st.sidebar.subheader("🤖 Agent 6 AI Narrative")
    provider = st.sidebar.selectbox(
        "Insight Engine",
        options=["Built-in NLG (Free)", "OpenAI", "Google Gemini"],
    )
    api_key = ""
    if provider != "Built-in NLG (Free)":
        api_key = st.sidebar.text_input(f"{provider} API Key (optional)", type="password")

    return provider, api_key


def apply_slicers(df: pd.DataFrame, schema: dict) -> pd.DataFrame:
    """Render sidebar dimensional filters and return the filtered DataFrame."""
    st.sidebar.divider()
    st.sidebar.subheader("🎛️ Dashboard Filters")

    reg_col = schema.get("region") or "Region"
    cat_col = schema.get("category") or "Category"
    seg_col = schema.get("segment") or "Segment"

    filtered = df.copy()
    for label, col in [("Batch Source", "batch_source"), ("Region", reg_col), ("Category", cat_col), ("Segment", seg_col)]:
        if col in filtered.columns:
            options = sorted(filtered[col].dropna().astype(str).unique().tolist())
            selected = st.sidebar.multiselect(label, options=options, default=options)
            if selected:
                filtered = filtered[filtered[col].astype(str).isin(selected)]
            else:
                return filtered.iloc[0:0]
    return filtered


def main() -> None:
    init_session_state()
    provider, api_key = render_sidebar()

    historical_df = load_historical_baseline()
    new_df = st.session_state["new_df"]
    ingest_mode = st.session_state["ingest_mode"]
    source_meta = st.session_state["source_meta"]

    orchestrator = MainOrchestrator()
    base_ctx = orchestrator.run_pipeline(
        historical_df=historical_df,
        new_df=new_df,
        ingest_mode=ingest_mode,
        source_meta=source_meta,
        llm_config={"provider": provider, "api_key": api_key},
    )

    filtered_df = apply_slicers(base_ctx.clean_df, base_ctx.schema_map)
    if filtered_df.empty:
        st.warning("No records match your current sidebar filter selection. Adjust filters to view analytics.")
        return

    if len(filtered_df) < len(base_ctx.clean_df):
        ctx = orchestrator.recompute_filtered_view(base_ctx, filtered_df)
    else:
        ctx = base_ctx

    # Top Header
    col_h1, col_h2 = st.columns([3, 1.4])
    with col_h1:
        st.title("📊 InsightFlow AI")
        st.caption("Autonomous AI Data Analytics Department • Main Orchestrator + 6 Specialized Agents")
    with col_h2:
        has_new = new_df is not None and not new_df.empty
        if has_new:
            st.success(f"🟢 **Live Delta Active**\n\nSource: `{source_meta.get('label', 'New Data')}` ({len(new_df):,} rows)")
        else:
            st.info("🔵 **Historical Baseline Active**\n\nSuperstore 2022–2024 • Upload or click *Load New Batch*")

    # Agent Orchestration Status Strip
    st.markdown("##### 🧠 Main Orchestrator (AI Manager) — Live Pipeline Trace")
    agent_cols = st.columns(6)
    for col, log in zip(agent_cols, ctx.agent_logs):
        with col:
            icon = "✅" if log["status"] == "Completed" else "⚠️"
            st.markdown(
                f"""
                <div class="agent-card">
                    <div class="agent-title">{icon} {log['agent']}</div>
                    <div class="agent-role">{log['role']}</div>
                    <div class="agent-meta">{log['duration_ms']} ms</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")

    # Main Management Tabs
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "📈 Management Dashboard",
            "🔮 Advanced Analytics (ML)",
            "📝 Final AI Executive Report",
            "🛠️ Data Pipeline & Audit",
        ]
    )

    # TAB 1: Management Dashboard
    with tab1:
        curr = ctx.current_kpis
        deltas = ctx.delta_kpis

        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric(
            "Total Sales",
            f"${curr['total_sales']:,.0f}",
            delta=f"{deltas['total_sales']['pct']:+.1f}% vs. baseline",
        )
        k2.metric(
            "Total Profit",
            f"${curr['total_profit']:,.0f}",
            delta=f"{deltas['total_profit']['pct']:+.1f}% vs. baseline",
        )
        k3.metric(
            "Profit Margin",
            f"{curr['profit_margin_pct']:.2f}%",
            delta=f"{deltas['profit_margin_pct']['diff']:+.2f} pts",
        )
        k4.metric(
            "Total Orders",
            f"{curr['total_orders']:,}",
            delta=f"{deltas['total_orders']['pct']:+.1f}% vs. baseline",
        )
        k5.metric(
            "Avg Order Value",
            f"${curr['avg_order_value']:,.2f}",
            delta=f"{deltas['avg_order_value']['pct']:+.1f}% vs. baseline",
        )

        st.divider()
        c1, c2 = st.columns(2)
        if "trend" in ctx.charts:
            c1.plotly_chart(ctx.charts["trend"], use_container_width=True)
        if "category" in ctx.charts:
            c2.plotly_chart(ctx.charts["category"], use_container_width=True)

        c3, c4 = st.columns(2)
        if "region" in ctx.charts:
            c3.plotly_chart(ctx.charts["region"], use_container_width=True)
        if "scatter" in ctx.charts:
            c4.plotly_chart(ctx.charts["scatter"], use_container_width=True)

    # TAB 2: Advanced Analytics
    with tab2:
        adv = ctx.advanced_summary
        a1, a2, a3 = st.columns(3)
        a1.metric("Next Month Sales Forecast", f"${adv.get('next_month_sales', 0):,.0f}", delta=f"{adv.get('forecast_growth_pct', 0):+.1f}% run-rate")
        a2.metric("Detected Anomalies", f"{adv.get('anomaly_count', 0)}", delta=f"{adv.get('new_batch_anomaly_count', 0)} in New Data", delta_color="inverse")
        a3.metric("Behavioral Clusters", f"{adv.get('cluster_count', 0)} Segments")

        if "forecast" in ctx.charts:
            st.plotly_chart(ctx.charts["forecast"], use_container_width=True)

        col_adv1, col_adv2 = st.columns([1.3, 1])
        with col_adv1:
            st.subheader("🚨 Statistical Anomaly Alerts")
            if ctx.anomalies_df.empty:
                st.info("No extreme revenue or margin anomalies detected in this data view.")
            else:
                st.dataframe(ctx.anomalies_df, use_container_width=True, hide_index=True)

        with col_adv2:
            st.subheader("🎯 K-Means Customer / Order Clusters")
            if ctx.segments_df.empty:
                st.info("Insufficient records for K-Means clustering.")
            else:
                st.dataframe(ctx.segments_df, use_container_width=True, hide_index=True)

    # TAB 3: Final AI Report
    with tab3:
        ins = ctx.insights
        st.caption(f"Generated by Agent 6 • Mode: **{ins.get('mode', 'Deterministic NLG')}**")

        st.info(f"**Executive Summary:** {ins.get('executive_summary', '')}")

        r_col1, r_col2 = st.columns(2)
        with r_col1:
            st.subheader("🚀 Key Growth Drivers")
            for item in ins.get("drivers", []):
                st.markdown(f"- {item}")
        with r_col2:
            st.subheader("⚠️ Risk & Margin Alerts")
            for item in ins.get("risks", []):
                st.markdown(f"- {item}")

        st.subheader("✅ Strategic Recommendations")
        for idx, rec in enumerate(ins.get("recommendations", []), start=1):
            st.markdown(f"{idx}. {rec}")

        st.divider()
        d1, d2, d3 = st.columns(3)
        d1.download_button(
            "⬇️ Download Report (.md)",
            data=report_to_markdown(ctx),
            file_name="insightflow_ai_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
        d2.download_button(
            "⬇️ Download Report (.html)",
            data=report_to_html(ctx),
            file_name="insightflow_ai_report.html",
            mime="text/html",
            use_container_width=True,
        )
        d3.download_button(
            "⬇️ Download Cleaned Data (.csv)",
            data=dataframe_to_csv_bytes(ctx.clean_df),
            file_name="insightflow_cleaned_data.csv",
            mime="text/csv",
            use_container_width=True,
        )

        with st.expander("Preview Full Markdown Report"):
            st.markdown(ctx.final_report_md)

    # TAB 4: Data Pipeline & Audit
    with tab4:
        clean_rep = ctx.cleaning_report
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Rows Ingested", f"{clean_rep.get('rows_before', 0):,}")
        m2.metric("Clean Rows", f"{clean_rep.get('rows_after', 0):,}")
        m3.metric("Duplicates Removed", f"{clean_rep.get('duplicates_removed', 0)}")
        m4.metric("Nulls Imputed", f"{clean_rep.get('missing_values_fixed', 0)}")

        st.subheader("📋 Agent Execution Log")
        st.dataframe(pd.DataFrame(ctx.agent_logs), use_container_width=True, hide_index=True)

        p1, p2 = st.columns(2)
        with p1:
            st.subheader("🧭 Auto-Detected Schema Mapping")
            schema_df = pd.DataFrame(
                [{"Canonical Field": k, "Mapped Column": v or "Auto-Generated"} for k, v in ctx.schema_map.items()]
            )
            st.dataframe(schema_df, use_container_width=True, hide_index=True)
        with p2:
            st.subheader("📦 Batch Comparison Summary")
            if "batch_summary" in ctx.breakdowns:
                st.dataframe(ctx.breakdowns["batch_summary"], use_container_width=True, hide_index=True)

        st.subheader("🔍 Cleaned Dataset Preview (Latest 50 Rows)")
        visible_cols = [c for c in ctx.clean_df.columns if not str(c).startswith("_")]
        st.dataframe(ctx.clean_df[visible_cols].tail(50), use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
