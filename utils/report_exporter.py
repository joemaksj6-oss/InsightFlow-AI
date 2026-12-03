"""Export utilities for Final AI Report (Markdown, HTML) and cleaned CSV."""

from __future__ import annotations

import html
import re
import pandas as pd

from orchestrator.state import PipelineContext


def report_to_markdown(ctx: PipelineContext) -> str:
    """Return the Final AI Report Markdown string."""
    return ctx.final_report_md or "# InsightFlow AI Report\n\nNo report generated."


def report_to_html(ctx: PipelineContext) -> str:
    """Convert the Final AI Report Markdown into a clean, print-ready standalone HTML document."""
    md = report_to_markdown(ctx)
    lines = md.splitlines()
    html_parts = []
    in_table = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue
            if not in_table:
                html_parts.append("<table><thead><tr>" + "".join(f"<th>{html.escape(c)}</th>" for c in cells) + "</tr></thead><tbody>")
                in_table = True
            else:
                html_parts.append("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in cells) + "</tr>")
            continue
        elif in_table:
            html_parts.append("</tbody></table>")
            in_table = False

        if stripped.startswith("# "):
            html_parts.append(f"<h1>{html.escape(stripped[2:])}</h1>")
        elif stripped.startswith("## "):
            html_parts.append(f"<h2>{html.escape(stripped[3:])}</h2>")
        elif stripped == "---":
            html_parts.append("<hr/>")
        elif stripped.startswith("- ") or re.match(r"^\d+\.\s+", stripped):
            text = re.sub(r"^(-\s+|\d+\.\s+)", "", stripped)
            text = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", html.escape(text))
            text = re.sub(r"`(.*?)`", r"<code>\1</code>", text)
            html_parts.append(f"<p class='bullet'>• {text}</p>")
        elif stripped:
            text = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", html.escape(stripped))
            text = re.sub(r"`(.*?)`", r"<code>\1</code>", text)
            html_parts.append(f"<p>{text}</p>")

    if in_table:
        html_parts.append("</tbody></table>")

    body = "\n".join(html_parts)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>InsightFlow AI — Executive Report</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 900px; margin: 40px auto; padding: 0 24px; color: #0F172A; line-height: 1.6; }}
  h1 {{ color: #1E3A8A; border-bottom: 2px solid #2563EB; padding-bottom: 8px; }}
  h2 {{ color: #1E40AF; margin-top: 28px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 16px 0; }}
  th, td {{ border: 1px solid #CBD5E1; padding: 10px 12px; text-align: left; }}
  th {{ background: #F1F5F9; }}
  code {{ background: #F1F5F9; padding: 2px 6px; border-radius: 4px; }}
  .bullet {{ margin-left: 16px; }}
  hr {{ border: none; border-top: 1px solid #E2E8F0; margin: 24px 0; }}
</style>
</head>
<body>
{body}
</body>
</html>"""


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize cleaned DataFrame (excluding internal helper columns) to UTF-8 CSV bytes."""
    export_cols = [c for c in df.columns if not str(c).startswith("_")]
    return df[export_cols].to_csv(index=False).encode("utf-8")
