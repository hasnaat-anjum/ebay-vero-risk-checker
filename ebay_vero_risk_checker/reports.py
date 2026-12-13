"""Report renderers: terminal, Markdown, HTML, JSON and CSV."""

from __future__ import annotations

import csv
import html
import io
import json

from .brands import STARTER_LIST_NOTICE
from .models import ScanResult
from .rewrite import rewrite_suggestions
from .scoring import summarise

GRADE_MARK = {"Safe": "[OK]", "Caution": "[!]", "High risk": "[!!]",
              "Do not list": "[STOP]"}


def _summary_line(results: list[ScanResult]) -> str:
    s = summarise(results)
    g = s["by_grade"]
    return (f"{s['total']} listing(s): {g['Safe']} Safe, {g['Caution']} Caution, "
            f"{g['High risk']} High risk, {g['Do not list']} Do not list | "
            f"average score {s['average_score']}, max {s['max_score']}")


def render_terminal(results: list[ScanResult], show_fixes: bool = True) -> str:
    lines = ["eBay VeRO Risk Checker report", "=" * 32, _summary_line(results), ""]
    for result in results:
        listing = result.listing
        lines.append(f"{GRADE_MARK[result.grade]} {result.score}/100 "
                     f"{result.grade} -- {listing.title}")
        if listing.sku:
            lines.append(f"    SKU: {listing.sku}")
        if result.brands_detected:
            lines.append(f"    Brands detected: {', '.join(result.brands_detected)}")
        for finding in result.findings:
            lines.append(f"    - [{finding.severity}, +{finding.points}] "
                         f"{finding.message}")
            lines.append(f"      Fix: {finding.advice}")
        if not result.findings:
            lines.append("    - No risk signals found by the starter checks.")
        if show_fixes:
            for tip in rewrite_suggestions(listing, result):
                lines.append(f"    > {tip}")
        lines.append("")
    lines.append(STARTER_LIST_NOTICE)
    return "\n".join(lines)


def render_markdown(results: list[ScanResult]) -> str:
    s = summarise(results)
    g = s["by_grade"]
    lines = [
        "# eBay VeRO Risk Checker report", "",
        f"**{s['total']} listing(s)** -- {g['Safe']} Safe, {g['Caution']} "
        f"Caution, {g['High risk']} High risk, {g['Do not list']} Do not "
        f"list. Average score {s['average_score']}, max {s['max_score']}.",
        "",
        "| Score | Grade | SKU | Title | Brands |",
        "| ---: | --- | --- | --- | --- |",
    ]
    for r in results:
        title = r.listing.title.replace("|", "\\|")
        lines.append(f"| {r.score} | {r.grade} | {r.listing.sku} | {title} | "
                     f"{', '.join(r.brands_detected)} |")
    lines.append("")
    for r in results:
        lines += [f"## {r.score}/100 {r.grade} -- {r.listing.title}", ""]
        if r.findings:
            for f in r.findings:
                lines.append(f"- **[{f.severity}, +{f.points}]** {f.message}")
                lines.append(f"  - Fix: {f.advice}")
        else:
            lines.append("- No risk signals found by the starter checks.")
        lines.append("")
        for tip in rewrite_suggestions(r.listing, r):
            lines.append(f"> {tip}")
        lines.append("")
    lines += ["---", "", f"*{STARTER_LIST_NOTICE}*", ""]
    return "\n".join(lines)


def render_html(results: list[ScanResult]) -> str:
    """Self-contained HTML report (inline CSS, no external assets)."""
    s = summarise(results)
    g = s["by_grade"]
    colours = {"Safe": "#137333", "Caution": "#b06000",
               "High risk": "#c5221f", "Do not list": "#7b1fa2"}
    cards = []
    for r in results:
        items = "".join(
            f"<li><strong>[{html.escape(f.severity)}, +{f.points}]</strong> "
            f"{html.escape(f.message)}<br><em>Fix:</em> {html.escape(f.advice)}</li>"
            for f in r.findings
        ) or "<li>No risk signals found by the starter checks.</li>"
        tips = "".join(f"<p class='tip'>{html.escape(t)}</p>"
                       for t in rewrite_suggestions(r.listing, r))
        cards.append(
            f"<section class='card'>"
            f"<h2><span class='score' style='color:{colours[r.grade]}'>"
            f"{r.score}/100 {html.escape(r.grade)}</span> "
            f"{html.escape(r.listing.title)}</h2>"
            f"<p class='meta'>SKU: {html.escape(r.listing.sku or '-')} | "
            f"Brands: {html.escape(', '.join(r.brands_detected) or 'none')}</p>"
            f"<ul>{items}</ul>{tips}</section>"
        )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>eBay VeRO Risk Checker report</title>
<style>
body{{font-family:system-ui,Arial,sans-serif;background:#f6f8fc;color:#1a1a2e;
margin:0;padding:24px}}
h1{{color:#0a1931}} .summary{{background:#0a1931;color:#fff;border-radius:10px;
padding:14px 18px}} .card{{background:#fff;border:1px solid #d9e1ec;
border-radius:10px;padding:16px 20px;margin:16px 0}} .meta{{color:#555}}
.tip{{background:#fff8e1;border-left:4px solid #ffc400;padding:8px 12px}}
footer{{color:#555;font-size:.9em;margin-top:24px}}
</style></head><body>
<h1>eBay VeRO Risk Checker report</h1>
<p class="summary">{s['total']} listing(s): {g['Safe']} Safe,
{g['Caution']} Caution, {g['High risk']} High risk,
{g['Do not list']} Do not list | average score {s['average_score']},
max {s['max_score']}</p>
{''.join(cards)}
<footer>{html.escape(STARTER_LIST_NOTICE)}</footer>
</body></html>
"""


def render_json(results: list[ScanResult]) -> str:
    return json.dumps(
        {"summary": summarise(results),
         "results": [r.to_dict() for r in results],
         "notice": STARTER_LIST_NOTICE},
        indent=2, ensure_ascii=False,
    )


def render_csv(results: list[ScanResult]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["score", "grade", "sku", "title", "brand_field",
                     "brands_detected", "finding_codes", "top_finding"])
    for r in results:
        writer.writerow([
            r.score, r.grade, r.listing.sku, r.listing.title, r.listing.brand,
            "; ".join(r.brands_detected),
            "; ".join(f.code for f in r.findings),
            r.findings[0].message if r.findings else "",
        ])
    return buffer.getvalue()


RENDERERS = {
    "terminal": render_terminal,
    "markdown": render_markdown,
    "md": render_markdown,
    "html": render_html,
    "json": render_json,
    "csv": render_csv,
}


def render(results: list[ScanResult], fmt: str) -> str:
    try:
        return RENDERERS[fmt.lower()](results)
    except KeyError:
        raise ValueError(
            f"Unknown format '{fmt}'. Choose: terminal, markdown, html, json, csv."
        ) from None
