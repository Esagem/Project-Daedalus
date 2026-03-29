"""
DOCX Executive Summary Generator — Mons Civitas Deal Analyzer
Produces a branded Word document that matches the Farmville reference style:
  title block → metrics banner → overview → thesis → plan → budget →
  financing → economics → distribution → sensitivity → conclusion
"""
from __future__ import annotations
import io
from datetime import date
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from models.deal import Deal
from engines import run_model

# ── Palette ───────────────────────────────────────────────────────────────────
AMBER  = RGBColor(0xD9, 0x77, 0x06)
DARK   = RGBColor(0x1C, 0x19, 0x17)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
GREY   = RGBColor(0x78, 0x71, 0x6C)
BLACK  = RGBColor(0x12, 0x10, 0x0F)
GREEN  = RGBColor(0x04, 0x78, 0x57)
RED_C  = RGBColor(0xB9, 0x1C, 0x1C)

AMBER_HEX  = "D97706"
DARK_HEX   = "1C1917"
WHITE_HEX  = "FFFFFF"
STONE_100  = "F5F5F4"
STONE_200  = "E7E5E4"

DEAL_TYPE_LABELS = {
    "buildToSell": "Build-to-Sell Townhome Development",
    "buildToRent": "Build-to-Rent Development",
    "valueAdd":    "Value-Add Acquisition",
    "landDev":     "Land Development",
}
CAT_LABELS = {
    "land": "Land (Net)", "hard": "Hard Costs",
    "soft": "Soft / G&A", "fee": "Fees", "financing": "Financing",
}


# ── Formatting helpers ────────────────────────────────────────────────────────

def _shade(cell, hex_color: str):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _no_space(para):
    para.paragraph_format.space_before = Pt(0)
    para.paragraph_format.space_after  = Pt(0)


def _run(para, text, bold=False, italic=False, color=None, size=9.5):
    r = para.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.name = "Calibri"
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = color
    return r


def _section_heading(doc, text: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after  = Pt(4)
    r = p.add_run(text.upper())
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(9)
    r.font.color.rgb = AMBER
    pPr = p._p.get_or_add_pPr()
    pb = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    bot.set(qn("w:val"), "single")
    bot.set(qn("w:sz"), "4")
    bot.set(qn("w:space"), "2")
    bot.set(qn("w:color"), AMBER_HEX)
    pb.append(bot)
    pPr.append(pb)
    return p


def _two_col_table(doc, rows: list[tuple[str, str]], col_widths=(2.6, 2.8)):
    tbl = doc.add_table(rows=len(rows), cols=2)
    tbl.style = "Table Grid"
    for i, (key, val) in enumerate(rows):
        row = tbl.rows[i]
        if i % 2 == 0:
            _shade(row.cells[0], STONE_100)
            _shade(row.cells[1], STONE_100)
        kp = row.cells[0].paragraphs[0]
        _no_space(kp)
        _run(kp, key, color=GREY, size=9)
        row.cells[0].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        vp = row.cells[1].paragraphs[0]
        _no_space(vp)
        vp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        _run(vp, str(val), bold=True, size=9)
        row.cells[1].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    for row in tbl.rows:
        row.cells[0].width = Inches(col_widths[0])
        row.cells[1].width = Inches(col_widths[1])
    return tbl


def _header_row(tbl_row, *headers):
    for ci, h in enumerate(headers):
        _shade(tbl_row.cells[ci], STONE_200)
        p = tbl_row.cells[ci].paragraphs[0]
        _no_space(p)
        _run(p, h, bold=True, color=GREY, size=9)
        tbl_row.cells[ci].vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def _data_row(tbl_row, *values, bold_cols=(), color_map=None):
    for ci, v in enumerate(values):
        p = tbl_row.cells[ci].paragraphs[0]
        _no_space(p)
        color = (color_map or {}).get(ci)
        _run(p, str(v), bold=(ci in bold_cols), color=color, size=9)
        tbl_row.cells[ci].vertical_alignment = WD_ALIGN_VERTICAL.CENTER


# ── Formatters ────────────────────────────────────────────────────────────────

def _fmt(n, prefix="$") -> str:
    if n is None:
        return "—"
    neg = n < 0
    a = abs(n)
    if a >= 1_000_000:
        s = f"{prefix}{a/1_000_000:.1f}M"
    elif a >= 1_000:
        s = f"{prefix}{round(a/1_000):,}K"
    else:
        s = f"{prefix}{round(a):,}"
    return f"({s})" if neg else s


def _pct(n, d=1) -> str:
    return f"{n*100:.{d}f}%" if n is not None else "—"


def _per_unit(total, units) -> str:
    if not units:
        return "—"
    return _fmt(total / units)


# ── Narrative generators ──────────────────────────────────────────────────────

def _thesis_bullets(deal: Deal, model: dict) -> list[str]:
    units = model["totalUnits"]
    peak  = model["peakCapital"]
    eff   = model["capEfficiency"]
    lp    = next((p for p in model["partnerReturns"] if p["role"] == "lp"), None)
    bullets: list[str] = []

    if deal.dealType == "buildToSell":
        bullets.append(
            "Presale strategy eliminates absorption risk — units are pre-committed "
            "before construction begins on each phase."
        )
        bullets.append(
            f"Net profit of {_fmt(model['netProfit'])} after all development costs, "
            f"financing, and commissions at a {_pct(model['margin'])} net margin."
        )
        bullets.append(
            f"Construction loan at {_pct(deal.financing.ltc, 0)} LTC limits equity "
            f"requirement to ~{_fmt(peak)} ({_pct(eff)} of total costs)."
        )
        if deal.phases:
            bullets.append(
                f"Phased delivery across {len(deal.phases)} phases over {deal.duration} months "
                "reduces concentration risk and enables course correction."
            )
    elif deal.dealType == "buildToRent":
        bullets.append(
            f"Construction and lease-up plan delivers {units} units to market over "
            f"{deal.duration} months."
        )
        if model.get("exitValue"):
            bullets.append(
                f"Exit value of {_fmt(model['exitValue'])} based on "
                f"{_pct(deal.exitCapRate or 0)} cap rate on stabilized NOI."
            )
        bullets.append(
            f"Peak capital of {_fmt(peak)} is {_pct(eff)} of total project cost — "
            "construction loan recycling equity through the lease-up phase."
        )
    elif deal.dealType == "valueAdd":
        bullets.append(
            f"Acquisition and renovation targets {_pct(model['margin'])} net margin "
            f"on {_fmt(model['totalRevenue'])} in total proceeds."
        )
        if model.get("exitValue"):
            bullets.append(f"Stabilized exit value: {_fmt(model['exitValue'])}.")
        bullets.append(
            f"Peak capital of {_fmt(peak)} ({_pct(eff)} of total cost)."
        )
    elif deal.dealType == "landDev":
        bullets.append(
            f"Land development delivers {units} lots across phases over {deal.duration} months."
        )
        bullets.append(
            f"Net profit of {_fmt(model['netProfit'])} at {_pct(model['margin'])} margin."
        )
        bullets.append(
            f"Peak capital of {_fmt(peak)} ({_pct(eff)} of total cost)."
        )

    if lp and lp.get("roi") is not None:
        bullets.append(
            f"Investor (LP) earns {_pct(lp['roi'])} ROI on peak capital deployed "
            f"({_pct(lp.get('annualized'))} annualized)."
        )

    fee_items = [c for c in deal.costs if c.category == "fee"]
    if fee_items:
        fee_total = sum(c.amount for c in fee_items)
        bullets.append(
            f"Development and management fees ({_fmt(fee_total)}) paid as budget line items, "
            "aligning operator incentives with project performance."
        )
    return bullets


def _conclusion_text(deal: Deal, model: dict) -> str:
    lp = next((p for p in model["partnerReturns"] if p["role"] == "lp"), None)
    type_label = DEAL_TYPE_LABELS.get(deal.dealType, deal.dealType).lower()
    loc = deal.location or "the target market"
    name = deal.name or "This project"

    base = (
        f"{name} represents a well-structured {type_label} opportunity with a clear path to "
        f"a {_pct(model['margin'])} net margin on {_fmt(model['totalRevenue'])} in revenue. "
    )
    if deal.dealType == "buildToSell":
        mid = (
            "The combination of a presale strategy, phased construction, and construction loan "
            "financing limits downside exposure while preserving strong upside. "
            f"Peak capital deployed of {_fmt(model['peakCapital'])} — just "
            f"{_pct(model['capEfficiency'])} of total project cost — demonstrates the capital "
            "efficiency of the phased model. "
        )
    else:
        mid = (
            f"The investment structure limits peak capital to {_fmt(model['peakCapital'])} "
            f"({_pct(model['capEfficiency'])} of total project cost). "
        )

    close = f"With {_fmt(model['netProfit'])} in projected net profit across a {deal.duration}-month timeline"
    if lp and lp.get("roi") is not None:
        close += f" and {_pct(lp['roi'])} projected LP ROI"
    close += (
        ", the project delivers attractive risk-adjusted returns for all partners. "
        "The pro forma workbook accompanying this summary provides full monthly cash flow "
        "modeling with adjustable inputs for live scenario analysis."
    )
    return base + mid + close


# ── Main generator ────────────────────────────────────────────────────────────

def generate_docx(deal: Deal) -> bytes:
    model = run_model(deal)
    units = model["totalUnits"]
    lp    = next((p for p in model["partnerReturns"] if p["role"] == "lp"), None)
    today = date.today().strftime("%B %Y")

    doc = Document()
    for sec in doc.sections:
        sec.top_margin    = Cm(1.8)
        sec.bottom_margin = Cm(1.8)
        sec.left_margin   = Cm(2.2)
        sec.right_margin  = Cm(2.2)

    # ── Header ────────────────────────────────────────────────────────────────
    p = doc.add_paragraph()
    _no_space(p)
    p.paragraph_format.space_after = Pt(2)
    _run(p, (deal.name or "Untitled Deal").upper(), bold=True, size=14, color=DARK)
    if deal.location:
        _run(p, f"  |  {deal.location}", size=11, color=GREY)

    p2 = doc.add_paragraph()
    _no_space(p2)
    p2.paragraph_format.space_after = Pt(10)
    type_label = DEAL_TYPE_LABELS.get(deal.dealType, deal.dealType)
    _run(p2, f"{type_label}  |  Investment Executive Summary  |  {today}", size=9, color=GREY)

    # ── Metrics banner ────────────────────────────────────────────────────────
    if units > 0:
        avg_rev = model["totalRevenue"] / units
        unit_line = f"{units} Units @ {_fmt(avg_rev)}"
    else:
        unit_line = "Total Revenue"

    banner_data = [
        (_fmt(model["totalRevenue"]),  unit_line),
        (_fmt(model["totalDevCosts"]), "Development Cost  Incl. Land & Soft Costs"),
        (_fmt(model["netProfit"]),     "Net Profit  After Financing"),
        (_pct(model["margin"]),        "Net Margin  All-In Return"),
    ]
    if model.get("irr") is not None:
        banner_data[3] = (_pct(model["irr"]), "Project IRR  Time-Adjusted")

    banner = doc.add_table(rows=1, cols=4)
    banner.style = "Table Grid"
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ci, (val, lbl) in enumerate(banner_data):
        cell = banner.rows[0].cells[ci]
        _shade(cell, DARK_HEX)
        p_val = cell.paragraphs[0]
        _no_space(p_val)
        p_val.alignment = WD_ALIGN_PARAGRAPH.CENTER
        val_color = RGBColor(0x34, 0xD3, 0x99) if ci == 2 else WHITE
        _run(p_val, val, bold=True, size=16, color=val_color)
        p_lbl = cell.add_paragraph()
        _no_space(p_lbl)
        p_lbl.paragraph_format.space_after = Pt(4)
        p_lbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _run(p_lbl, lbl, size=7.5, color=RGBColor(0xA8, 0xA2, 0x9E))

    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ── Project Overview ──────────────────────────────────────────────────────
    _section_heading(doc, "Project Overview")
    ov_rows: list[tuple[str, str]] = [
        ("Location", deal.location or "—"),
        ("Product Type", type_label),
    ]
    if deal.dealType == "buildToSell" and deal.phases:
        avg_p = model["totalRevenue"] / units if units else 0
        ov_rows += [
            ("Phases / Units",  f"{len(deal.phases)} phases, {units} total units"),
            ("Unit Price",      f"{_fmt(avg_p)} avg (escalated)"),
        ]
    elif deal.dealType == "buildToRent":
        ov_rows += [
            ("Units",          str(units)),
            ("Avg Monthly Rent", _fmt(deal.avgRent) if deal.avgRent else "—"),
            ("Exit Cap Rate",  _pct(deal.exitCapRate or 0)),
        ]
    elif deal.dealType == "valueAdd":
        ov_rows += [
            ("Acquisition Price", _fmt(deal.acquisitionPrice)),
            ("Stabilized NOI",   _fmt(deal.stabilizedNOI)),
            ("Exit Cap Rate",    _pct(deal.exitCapRate or 0)),
        ]
    elif deal.dealType == "landDev" and deal.ldPhases:
        total_lots = sum(p.lots for p in deal.ldPhases)
        ov_rows += [
            ("Total Lots",  str(total_lots)),
            ("Lot Price",   _fmt(deal.lotPrice) if deal.lotPrice else "—"),
        ]

    gp_name = next((p.name for p in deal.partners if p.role == "gp"), "Mons Civitas")
    ov_rows += [
        ("Project Timeline", f"{deal.duration} months"),
        ("Developer",        gp_name),
    ]
    if deal.dealType == "buildToSell":
        ov_rows.append(("Presale Strategy",
                         "Phases pre-sold; batch closings upon construction completion"))
    _two_col_table(doc, ov_rows)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ── Investment Thesis ─────────────────────────────────────────────────────
    _section_heading(doc, "Investment Thesis")
    loc_str = deal.location or "the target market"
    intro = doc.add_paragraph()
    _no_space(intro)
    intro.paragraph_format.space_after = Pt(6)
    _run(intro,
         f"{deal.name or 'This project'} is a {units}-unit {type_label.lower()} positioned in "
         f"{loc_str} with strong demand fundamentals and a clear path to a "
         f"{_pct(model['margin'])} net margin. The project structure minimizes equity exposure "
         "while delivering attractive returns across the capital stack.",
         size=9.5)

    for bullet in _thesis_bullets(deal, model):
        bp = doc.add_paragraph(style="List Bullet")
        _no_space(bp)
        bp.paragraph_format.space_after = Pt(3)
        bp.paragraph_format.left_indent = Inches(0.25)
        _run(bp, bullet, size=9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ── Development Plan ──────────────────────────────────────────────────────
    if deal.dealType == "buildToSell" and deal.phases:
        _section_heading(doc, "Development Plan")
        note = doc.add_paragraph()
        _no_space(note)
        note.paragraph_format.space_after = Pt(4)
        _run(note,
             f"The project delivers {units} units across {len(deal.phases)} construction phases. "
             f"Each phase targets a {deal.phases[0].absorbMonths}-month closing window following "
             "construction completion, with presales secured in advance.",
             size=9, color=GREY)

        esc = deal.escalation or 0
        phase_total_rev = 0
        tbl = doc.add_table(rows=1 + len(deal.phases) + 1, cols=6)
        tbl.style = "Table Grid"
        _header_row(tbl.rows[0], "Phase", "Units", "Unit Price", "Revenue", "Closing", "Duration")
        for i, ph in enumerate(deal.phases):
            price = ph.basePrice * ((1 + esc) ** i)
            rev   = price * ph.units
            phase_total_rev += rev
            vals = [ph.name, str(ph.units), _fmt(price), _fmt(rev),
                    f"Mo. {ph.closeMonth}", f"{ph.absorbMonths} months"]
            _data_row(tbl.rows[i + 1], *vals, bold_cols=(3,))
        # Totals row
        tr = tbl.rows[-1]
        for ci in range(6):
            _shade(tr.cells[ci], STONE_200)
        _data_row(tr, "TOTAL", str(units), "", _fmt(phase_total_rev),
                  f"{deal.duration} months", "", bold_cols=(0, 3))
        doc.add_paragraph().paragraph_format.space_after = Pt(2)

    elif deal.dealType == "landDev" and deal.ldPhases:
        _section_heading(doc, "Development Plan")
        esc = deal.lotEscalation or 0
        tbl = doc.add_table(rows=1 + len(deal.ldPhases) + 1, cols=5)
        tbl.style = "Table Grid"
        _header_row(tbl.rows[0], "Phase", "Lots", "Lot Price", "Revenue", "Close Mo.")
        total_lots = total_rev = 0
        for i, ph in enumerate(deal.ldPhases):
            price = (deal.lotPrice or 0) * ((1 + esc) ** i)
            rev   = price * ph.lots
            total_lots += ph.lots
            total_rev  += rev
            _data_row(tbl.rows[i + 1], ph.name, str(ph.lots), _fmt(price), _fmt(rev), str(ph.closeMonth))
        tr = tbl.rows[-1]
        for ci in range(5):
            _shade(tr.cells[ci], STONE_200)
        _data_row(tr, "TOTAL", str(total_lots), "", _fmt(total_rev), "", bold_cols=(0, 3))
        doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ── Development Budget ────────────────────────────────────────────────────
    _section_heading(doc, "Development Budget")
    cat_totals: dict[str, float] = {}
    for item in deal.costs:
        cat_totals[item.category] = cat_totals.get(item.category, 0) + item.amount
    commission = model["totalRevenue"] * (deal.commissionRate or 0.06) if deal.dealType == "buildToSell" else 0

    bud_display: list[tuple[str, float]] = []
    for cat in ["land", "hard", "soft", "fee", "financing"]:
        if cat in cat_totals:
            bud_display.append((CAT_LABELS.get(cat, cat), cat_totals[cat]))
    if commission:
        bud_display.append(("Commissions", commission))
    grand = sum(v for _, v in bud_display)
    per_unit_label = "Per Lot" if deal.dealType == "landDev" else "Per Unit"

    tbl = doc.add_table(rows=1 + len(bud_display) + 1, cols=3)
    tbl.style = "Table Grid"
    _header_row(tbl.rows[0], "Cost Category", "Amount", per_unit_label)
    for i, (cat_name, total) in enumerate(bud_display):
        _data_row(tbl.rows[i + 1], cat_name, _fmt(total), _per_unit(total, units))
    tr = tbl.rows[-1]
    for ci in range(3):
        _shade(tr.cells[ci], STONE_200)
    _data_row(tr, "TOTAL DEVELOPMENT COSTS", _fmt(grand), _per_unit(grand, units), bold_cols=(0, 1, 2))

    bud_note = doc.add_paragraph()
    bud_note.paragraph_format.space_before = Pt(4)
    bud_note.paragraph_format.space_after  = Pt(2)
    parts: list[str] = []
    if "land" in cat_totals:
        parts.append(f"Land costs of {_fmt(cat_totals['land'])} ({_per_unit(cat_totals['land'], units)}/unit)")
    if "hard" in cat_totals:
        parts.append(f"hard costs of {_fmt(cat_totals['hard'])} ({_per_unit(cat_totals['hard'], units)}/unit)")
    sc = cat_totals.get("soft", 0) + cat_totals.get("fee", 0)
    if sc:
        parts.append(f"soft costs and fees of {_fmt(sc)}")
    if commission:
        parts.append(f"realtor commission of {_fmt(commission)} ({_pct(deal.commissionRate or 0.06)} of revenue)")
    if parts:
        _run(bud_note, "Budget includes " + "; ".join(parts) + ".", size=8.5, color=GREY, italic=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ── Financing Structure ───────────────────────────────────────────────────
    _section_heading(doc, "Financing Structure")
    max_loan = model["totalDevCosts"] * deal.financing.ltc
    equity   = model["totalDevCosts"] - max_loan + model["origFee"]
    eq_pct   = equity / model["totalDevCosts"] if model["totalDevCosts"] else 0
    _two_col_table(doc, [
        ("Loan Type",               "Construction Loan"),
        ("Loan-to-Cost (LTC)",      _pct(deal.financing.ltc, 0)),
        ("Max Loan Commitment",     _fmt(max_loan)),
        ("Interest Rate",           f"{deal.financing.rate*100:.2f}%  annual"),
        ("Origination Fee",         f"{deal.financing.origPts*100:.1f} points  ({_fmt(model['origFee'])})"),
        ("Loan Term",               f"{deal.financing.term} months"),
        ("Total Interest Expense",  _fmt(model["totalInterest"])),
        ("Required Equity (Day 1)", _fmt(equity)),
        ("Equity as % of Costs",    _pct(eq_pct)),
    ])
    fin_note = doc.add_paragraph()
    fin_note.paragraph_format.space_before = Pt(4)
    fin_note.paragraph_format.space_after  = Pt(2)
    _run(fin_note,
         "The construction loan funds development costs as incurred. Phase closings repay "
         "the loan, with the balance returning to zero by project completion.",
         size=8.5, color=GREY, italic=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ── All-In Project Economics ──────────────────────────────────────────────
    _section_heading(doc, "All-In Project Economics")
    econ: list[tuple[str, str]] = [
        ("Total Revenue",              _fmt(model["totalRevenue"])),
        ("Total Development Costs",    _fmt(model["totalDevCosts"])),
        ("Construction Loan Interest", f"~{_fmt(model['totalInterest'])}"),
        ("Loan Origination Fee",       _fmt(model["origFee"])),
        ("Total All-In Cost",          _fmt(model["totalDevCosts"] + model["totalInterest"] + model["origFee"])),
    ]
    if model.get("exitValue"):
        econ.append(("Exit / Terminal Value", _fmt(model["exitValue"])))
    econ += [
        ("NET PROFIT",         _fmt(model["netProfit"])),
        ("Net Margin",         _pct(model["margin"])),
        ("Net Profit Per Unit", _per_unit(model["netProfit"], units)),
    ]
    if model.get("irr"):
        econ.append(("Project IRR", _pct(model["irr"])))
    _two_col_table(doc, econ)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ── Profit Distribution ───────────────────────────────────────────────────
    _section_heading(doc, "Profit Distribution")
    fee_items = [c for c in deal.costs if c.category == "fee"]
    if fee_items:
        fee_note = doc.add_paragraph()
        _no_space(fee_note)
        fee_note.paragraph_format.space_after = Pt(4)
        fee_total_str = _fmt(sum(c.amount for c in fee_items))
        _run(fee_note,
             f"Net profit is distributed per equity shares after all project costs including "
             f"{fee_total_str} in fees paid to operating partners as budget line items.",
             size=9)

    tbl = doc.add_table(rows=1 + len(model["partnerReturns"]) + 1, cols=5)
    tbl.style = "Table Grid"
    _header_row(tbl.rows[0], "Partner", "Share %", "Profit Share", "Total Payout", "ROI on Peak")
    total_payout = 0
    for i, p in enumerate(model["partnerReturns"]):
        total_payout += p["total"]
        roi_str = _pct(p["roi"]) if p.get("roi") is not None else "—"
        _data_row(tbl.rows[i + 1],
                  p["name"], _pct(p["equityShare"]), _fmt(p.get("equity", 0)),
                  _fmt(p["total"]), roi_str,
                  bold_cols=(3,), color_map={3: AMBER})
    tr = tbl.rows[-1]
    for ci in range(5):
        _shade(tr.cells[ci], STONE_200)
    _data_row(tr, "Total", "100%", "", _fmt(total_payout), "", bold_cols=(0, 3))

    if fee_items:
        dn = doc.add_paragraph()
        dn.paragraph_format.space_before = Pt(4)
        dn.paragraph_format.space_after  = Pt(2)
        names = " and ".join(c.name for c in fee_items[:2])
        _run(dn,
             f"Note: {names} ({_fmt(sum(c.amount for c in fee_items))} total) are paid as "
             "project costs during the build, not added on top of the profit split.",
             size=8.5, color=GREY, italic=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ── Sensitivity Analysis ──────────────────────────────────────────────────
    _section_heading(doc, "Sensitivity Analysis")
    sens_intro = doc.add_paragraph()
    _no_space(sens_intro)
    sens_intro.paragraph_format.space_after = Pt(4)
    _run(sens_intro,
         "The table below illustrates net profit impact under various stress scenarios. "
         "Interest costs compound these impacts, as higher costs or delays increase loan draws.",
         size=9)

    from engines import run_model as _rm
    scenarios = [
        ("Base Case",          0,    0),
        ("Cost +5%",           0.05, 0),
        ("Cost +10%",          0.10, 0),
        ("Price -5%",          0,   -0.05),
        ("Price -10%",         0,   -0.10),
        ("Cost +10% / Price -10%", 0.10, -0.10),
    ]
    tbl2 = doc.add_table(rows=1 + len(scenarios), cols=6)
    tbl2.style = "Table Grid"
    _header_row(tbl2.rows[0], "Scenario", "Cost Adj.", "Price Adj.", "Net Profit", "Margin",
                "Inv. ROI" if lp else "")
    for i, (name, cost_adj, price_adj) in enumerate(scenarios):
        d2 = deal.model_copy(deep=True)
        d2.sensitivity.costAdj  = cost_adj
        d2.sensitivity.priceAdj = price_adj
        m2 = _rm(d2)
        slp  = next((p for p in m2["partnerReturns"] if p["role"] == "lp"), None)
        pc   = GREEN if m2["netProfit"] > 0 else RED_C
        if name == "Base Case":
            for ci in range(6):
                _shade(tbl2.rows[i + 1].cells[ci], STONE_100)
        _data_row(tbl2.rows[i + 1],
                  name,
                  f"+{_pct(cost_adj, 0)}" if cost_adj else "—",
                  _pct(price_adj, 0) if price_adj else "—",
                  _fmt(m2["netProfit"]),
                  _pct(m2["margin"]),
                  _pct(slp["roi"]) if slp and slp.get("roi") is not None else "—",
                  bold_cols=(0, 3), color_map={3: pc})
    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # ── Development Team ──────────────────────────────────────────────────────
    _section_heading(doc, "Development Team")
    gp_partners = [p for p in deal.partners if p.role == "gp"]
    team_rows = [(p.name, "Principal / Developer") for p in gp_partners] or [("Mons Civitas", "Developer")]
    team_rows.append(("Contact", "[To be provided]"))
    _two_col_table(doc, team_rows)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ── Supporting Documents ──────────────────────────────────────────────────
    _section_heading(doc, "Supporting Documents")
    sp = doc.add_paragraph()
    _no_space(sp)
    sp.paragraph_format.space_after = Pt(4)
    _run(sp, "The following materials are available as companion documents to this executive summary:", size=9)
    for item in [
        f"{deal.name or 'Deal'} Pro Forma Workbook (Assumptions, Dev Budget, Monthly Cash Flow, Returns)",
        "Site Development Budget",
        "Phase I Environmental Site Assessment (if applicable)",
    ]:
        bp = doc.add_paragraph(style="List Bullet")
        _no_space(bp)
        bp.paragraph_format.space_after = Pt(2)
        bp.paragraph_format.left_indent = Inches(0.25)
        _run(bp, item, size=9)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # ── Conclusion ────────────────────────────────────────────────────────────
    _section_heading(doc, "Conclusion")
    conc = doc.add_paragraph()
    _no_space(conc)
    conc.paragraph_format.space_after = Pt(10)
    _run(conc, _conclusion_text(deal, model), size=9.5)

    # ── Footer ────────────────────────────────────────────────────────────────
    fp = doc.add_paragraph()
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _run(fp, f"Confidential — Mons Civitas — {date.today().year}", color=GREY, size=8)
    fp2 = doc.add_paragraph()
    fp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _run(fp2,
         "This analysis is for informational purposes only and does not constitute financial advice.",
         color=GREY, size=8, italic=True)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
