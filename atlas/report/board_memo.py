"""Two-page board memo, built from the same JSON export the web app reads so every figure traces back to a run."""
import argparse
import json
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INK = colors.HexColor("#1b2430")
MUTED = colors.HexColor("#56606d")
RULE = colors.HexColor("#c9ced6")
AMBER = colors.HexColor("#fdf3dc")
AMBER_EDGE = colors.HexColor("#d9a21b")

body = ParagraphStyle("body", fontName="Helvetica", fontSize=10.5, leading=14, textColor=INK, spaceAfter=5)
small = ParagraphStyle("small", parent=body, fontSize=8.5, leading=11, textColor=MUTED, spaceAfter=0)
cell = ParagraphStyle("cell", parent=body, fontSize=9, leading=11.5, spaceAfter=0)
h1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=INK, spaceAfter=3)
h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=INK, spaceBefore=7, spaceAfter=3)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=11, bulletIndent=0, spaceAfter=3)


def money(v: float) -> str:
    if abs(v) >= 1e9:
        return f"£{v / 1e9:,.2f}bn"
    return f"£{v / 1e6:,.1f}m" if abs(v) >= 1e6 else f"£{v / 1e3:,.0f}k"


def load(data: Path) -> dict:
    return {f.stem: json.loads(f.read_text()) for f in data.glob("*.json")}


def table(rows, widths, header=True, align_right_from=1):
    t = Table([[Paragraph(str(c), cell) if not isinstance(c, Paragraph) else c for c in r] for r in rows],
              colWidths=widths, hAlign="LEFT")
    style = [
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
    ]
    if header:
        style += [("LINEBELOW", (0, 0), (-1, 0), 0.9, INK)]
    t.setStyle(TableStyle(style))
    return t


def synthetic_box(text: str):
    t = Table([[Paragraph(text, cell)]], colWidths=[174 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), AMBER), ("LINEBEFORE", (0, 0), (0, -1), 3, AMBER_EDGE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return t


def build(data: Path, out: Path) -> None:
    d = load(data)
    s, opps, winners = d["summary"], d["opportunities"], d["winners"]
    impact = {r["metric"]: r for r in s["impact"]}
    mw = [o for o in opps if o["must_win_rank"]]
    mw_tenders = [o for o in mw if o["kind"] == "tender"]
    still_open = sorted(o["tender_deadline"][:10] for o in mw_tenders
                        if o["tender_deadline"] and o["tender_deadline"][:10] > s["window"][1][:10])
    closed = sum(1 for o in mw_tenders if o["tender_deadline"] and o["tender_deadline"][:10] <= s["window"][1][:10])
    no_deadline = len(mw_tenders) - len(still_open) - closed
    missing = [w for w in winners if not w["in_crm"]]
    missing_value = sum(w["awarded_value_gbp"] or 0 for w in missing)
    total_value = sum(w["awarded_value_gbp"] or 0 for w in winners)
    rb = s["rebalance"]
    me = s["match_eval"]
    start, end = (date.fromisoformat(x[:10]) for x in s["window"])
    window = f"{start:%B} to {date.fromordinal(end.toordinal() - 1):%B %Y}"

    story = [
        Paragraph("Board memo", small),
        Paragraph("Where our construction sales effort should go", h1),
        Paragraph(f"Fernbrook Building Products (fictional) · From: Jay Neelanarayanan · Public notices, {window}", small),
        Spacer(1, 6),
        synthetic_box("<b>Synthetic CRM.</b> Fernbrook, its reps, territories, accounts, win rates and every figure "
                      "priced in pipeline or revenue are generated. The tenders, awards, buyers and winning companies "
                      "are real UK public data. This memo shows the method; it is not a finding about any real company."),
        Spacer(1, 4),
        Paragraph("Summary", h2),
        Paragraph(f"<b>A short list carries most of the value.</b> Of {s['opportunities']:,} public construction "
                  f"opportunities in three months, {s['must_win']['count']} hold {s['must_win']['score_share']:.0%} of "
                  f"the weighted score. {len(mw_tenders)} are tenders not yet awarded: {len(still_open)} were still open "
                  f"on {end:%-d %b %Y} (the first closing {date.fromisoformat(still_open[0]):%-d %b}), {closed} had "
                  f"closed and await an award, and {no_deadline} gave no deadline. The list goes stale within weeks.",
                  bullet, bulletText="•"),
        Paragraph(f"<b>The CRM is missing most winners.</b> {len(missing)} of {len(winners)} companies that won work "
                  f"aren't in it, and they won {money(missing_value)} of the {money(total_value)} awarded to "
                  f"companies we could identify.", bullet, bulletText="•"),
        Paragraph(f"<b>Territories are unevenly loaded.</b> Market potential per rep differs "
                  f"{rb['max_min_potential_per_rep']['before']:.0f}× between the best- and worst-served territories. "
                  f"Moving {rb['reps_moved']['after']:.0f} of 300 reps cuts that to "
                  f"{rb['max_min_potential_per_rep']['after']:.0f}× with no change in headcount.",
                  bullet, bulletText="•"),
        Paragraph("<b>Ask:</b> approve an 8-week pilot in two regions, with a named manager approving the daily "
                  "proposed actions, before any change to territories.", bullet, bulletText="•"),
        Paragraph("What was measured", h2),
        Paragraph(f"Every UK public construction tender and award published on Find a Tender and Contracts Finder "
                  f"in the window, rolled up to {s['projects']:,} projects and matched to the Companies House "
                  f"register. Each opportunity is scored as <i>value × materials share × chance of winning × "
                  f"product fit</i>; all weights are written down in the decision pack. Supplier matching was "
                  f"tested blind on the {me['suppliers']} winners that publish a company number: "
                  f"{me['auto_correct']} of {me['auto_links']} automatic links were correct "
                  f"({me['auto_correct'] / me['auto_links']:.1%}).", body),
        Paragraph("The top of the must-win list", h2),
    ]

    rows = [["#", "Project", "Buyer", "Stage", "Value", "Score"]]
    for o in mw[:6]:
        flag = " (framework)" if o["is_framework"] else ""
        if o["kind"] == "award":
            stage = "awarded"
        elif o["tender_deadline"] and o["tender_deadline"][:10] > s["window"][1][:10]:
            stage = f"tender, closes {date.fromisoformat(o['tender_deadline'][:10]):%-d %b}"
        else:
            stage = "tender, not yet awarded"
        title = o["title"] if len(o["title"]) <= 70 else o["title"][:68].rstrip() + "…"
        rows.append([o["must_win_rank"], title, o["buyer_name"], stage + flag,
                     money(o["value_gbp"]), money(o["score"])])
    story.append(table(rows, [7 * mm, 62 * mm, 45 * mm, 26 * mm, 17 * mm, 17 * mm]))
    story.append(Spacer(1, 2))
    story.append(Paragraph(f"Values of £100m or more are flagged to confirm scope; framework ceilings count at a "
                           f"quarter. Full list of {len(mw)} with links to the public notices: decision pack §2.", small))

    story += [
        PageBreak(),
        Paragraph("What a pilot is worth, and what it costs", h2),
        Paragraph("If reps work their weekly priority lists for one notice window, the model gives this range. "
                  "It rests on synthetic win rates and on materials-share assumptions shifted ±10 points between "
                  "cases, so read it as an order of magnitude, not a forecast.", body),
    ]
    rows = [["", "Cautious", "Central", "Optimistic"],
            ["Priority items worked", *(f"{impact['items_worked'][k]:,.0f}" for k in ("cautious", "central", "optimistic"))],
            ["New pipeline not already in the CRM", *(money(impact['new_pipeline_gbp'][k]) for k in ("cautious", "central", "optimistic"))],
            ["Expected value of materials packages", *(money(impact['expected_revenue_gbp'][k]) for k in ("cautious", "central", "optimistic"))],
            ["Rep FTE needed to work them", *(f"{impact['fte_needed'][k]:.1f}" for k in ("cautious", "central", "optimistic"))],
            ["Rep FTE freed by closing stale CRM opportunities", *(f"{impact['fte_freed_by_closing_stale'][k]:.1f}" for k in ("cautious", "central", "optimistic"))]]
    story.append(table(rows, [80 * mm, 31 * mm, 31 * mm, 31 * mm]))
    story.append(Spacer(1, 2))
    story.append(Paragraph(f"In the central case, closing opportunities the CRM still shows as open but that have had "
                           f"no activity frees {impact['fte_freed_by_closing_stale']['central']:.1f} FTE against "
                           f"{impact['fte_needed']['central']:.1f} needed, so the pilot should need no new hires. In the "
                           f"cautious case it falls short by "
                           f"{impact['fte_needed']['cautious'] - impact['fte_freed_by_closing_stale']['cautious']:.1f} FTE.", small))

    story += [
        Paragraph("What I propose", h2),
        Paragraph("<b>Weeks 1–3:</b> load the real CRM and customer list for two regions; sales ops checks a sample "
                  "of 50 matches; publish the true coverage gap.", bullet, bulletText="•"),
        Paragraph("<b>Weeks 4–5:</b> senior reps challenge the must-win ranking and the weights are adjusted in the "
                  "open; territory analysis on real headcount.", bullet, bulletText="•"),
        Paragraph("<b>Weeks 6–8:</b> the daily agent runs for the pilot regions. A named manager approves or rejects "
                  "each proposal (about 10 minutes a day); every decision is logged. Board pack in week 8.",
                  bullet, bulletText="•"),
        Paragraph("Nothing is sent to customers and nothing is written to the CRM automatically. Success is judged on "
                  "the share of must-win projects not in the CRM at the start and end, proposals approved per week, "
                  "and pipeline created from approved actions against the same weeks last year.", body),
        Paragraph("Decisions requested", h2),
        Paragraph("1. Approve the pilot and name a sponsor and one sales ops contact (about 3 hours a week).",
                  bullet, bulletText=""),
        Paragraph("2. Grant read-only CRM and ERP access by the end of week 1.", bullet, bulletText=""),
        Paragraph("3. Hold territory changes until the pilot reports. The rebalance is a starting point, not a "
                  "decision.", bullet, bulletText=""),
        Paragraph("Risks and limits", h2),
        Paragraph("<b>Three months is thin.</b> One large framework can swing a territory. I would want twelve months "
                  "of data, and private-sector projects, before moving people.", bullet, bulletText="•"),
        Paragraph(f"<b>Matching isn't perfect.</b> {me['auto_correct'] / me['auto_links']:.1%} precision was measured "
                  "on suppliers that publish a company number; those without one are probably harder. Uncertain "
                  "matches are flagged \"verify first\" rather than acted on.", bullet, bulletText="•"),
        Paragraph("<b>Public data has gaps.</b> 37% of projects carry only a generic construction code, and framework "
                  "ceilings are not contract values. Both are handled and flagged, not hidden.",
                  bullet, bulletText="•"),
        Paragraph("<b>Adoption.</b> The list only helps if reps trust it, which is why they review the ranking "
                  "before the agent goes live.", bullet, bulletText="•"),
        Spacer(1, 6),
        Paragraph(f"Every figure comes from one run over notices published {window}, snapshot built "
                  f"{s['generated_at'][:10]}. Reproduce it with <font face='Courier'>scripts/run_full.sh</font> and "
                  f"<font face='Courier'>python -m atlas.report.board_memo</font>; assumptions are in "
                  f"docs/decision-pack.md §7. Code and method: github.com/jaygoneelz/market-atlas", small),
    ]

    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=14 * mm, title="Board memo: where our construction sales effort should go",
                            author="Jay Neelanarayanan")
    doc.build(story)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Write the two-page board memo PDF")
    p.add_argument("--data", default="app/public/data")
    p.add_argument("--out", default="docs/board-memo.pdf")
    a = p.parse_args(argv)
    build(Path(a.data), Path(a.out))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
