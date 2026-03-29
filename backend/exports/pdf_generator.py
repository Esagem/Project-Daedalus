"""
PDF Export — Mons Civitas Deal Analyzer
Generates a branded investor PDF using reportlab (pure Python, no system deps,
no frontend required).
"""
from __future__ import annotations
import io
from datetime import date

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether,
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

from models.deal import Deal
from engines import run_model

# ── Palette ──────────────────────────────────────────────────────────────────
C_DARK    = colors.HexColor("#0c0a09")   # stone-950
C_CARD    = colors.HexColor("#1c1917")   # stone-900
C_BORDER  = colors.HexColor("#292524")   # stone-800
C_AMBER   = colors.HexColor("#d97706")   # amber-600
C_AMBER_L = colors.HexColor("#fbbf24")   # amber-400
C_STONE5  = colors.HexColor("#78716c")   # stone-500
C_STONE3  = colors.HexColor("#d6d3d1")   # stone-300
C_WHITE   = colors.white
C_EMERALD = colors.HexColor("#34d399")
C_RED     = colors.HexColor("#f87171")
C_INDIGO  = colors.HexColor("#818cf8")

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm


# ── Styles ────────────────────────────────────────────────────────────────────

def _styles():
    base = {"fontName": "Helvetica", "fontSize": 9, "leading": 13, "textColor": C_STONE3}
    return {
        "title":    ParagraphStyle("title",    fontName="Helvetica-Bold",  fontSize=18, textColor=C_WHITE,   leading=22),
        "subtitle": ParagraphStyle("subtitle", fontName="Helvetica",       fontSize=10, textColor=C_AMBER,   leading=14),
        "date":     ParagraphStyle("date",     fontName="Helvetica",       fontSize=8,  textColor=C_STONE5,  leading=12),
        "h2":       ParagraphStyle("h2",       fontName="Helvetica-Bold",  fontSize=8,  textColor=C_WHITE,   leading=12,
                                   backColor=C_AMBER, borderPadding=(3,6,3,6)),
        "label":    ParagraphStyle("label",    fontName="Helvetica",       fontSize=8,  textColor=C_STONE5,  leading=12),
        "body":     ParagraphStyle("body",     **base),
        "bold":     ParagraphStyle("bold",     fontName="Helvetica-Bold",  fontSize=9,  textColor=C_WHITE,   leading=13),
        "mono":     ParagraphStyle("mono",     fontName="Courier-Bold",    fontSize=9,  textColor=C_AMBER_L, leading=13),
        "small":    ParagraphStyle("small",    fontName="Helvetica",       fontSize=7.5,textColor=C_STONE5,  leading=11),
        "bullet":   ParagraphStyle("bullet",   fontName="Helvetica",       fontSize=8.5,textColor=C_STONE3,  leading=12,
                                   leftIndent=10, bulletIndent=0),
        "footer":   ParagraphStyle("footer",   fontName="Helvetica",       fontSize=7,  textColor=C_STONE5,
                                   alignment=TA_CENTER, leading=10),
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _fmt(v) -> str:
    if v is None: return "—"
    return f"${v:,.0f}"

def _pct(v) -> str:
    if v is None: return "—"
    return f"{v*100:.1f}%"

def _per_unit(v, units) -> str:
    if not v or not units: return "—"
    return f"${v/units:,.0f}"

def _section(styles, title: str):
    """Returns a section header paragraph."""
    return Paragraph(f"<b>{title.upper()}</b>", styles["h2"])

def _two_col(data: list[tuple], styles, col_w=None):
    """A clean two-column label/value table."""
    col_w = col_w or [75*mm, 75*mm]
    rows = []
    for row in data:
        if len(row) == 2:
            label, val = row
            rows.append([
                Paragraph(label, styles["label"]),
                Paragraph(str(val), styles["mono"]),
            ])
        else:
            # 4-column row: label1 val1 label2 val2
            l1, v1, l2, v2 = row
            rows.append([
                Paragraph(l1, styles["label"]),
                Paragraph(str(v1), styles["mono"]),
                Paragraph(l2, styles["label"]),
                Paragraph(str(v2), styles["mono"]),
            ])
    n_cols = max(len(r) for r in rows) if rows else 2
    if n_cols == 4:
        cw = [42*mm, 40*mm, 42*mm, 40*mm]
    else:
        cw = [90*mm, 74*mm]
    t = Table(rows, colWidths=cw)
    t.setStyle(TableStyle([
        ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("LINEBELOW",  (0,0), (-1,-1), 0.3, C_BORDER),
    ]))
    return t

def _budget_table(deal: Deal, model: dict, styles):
    units = model.get("totalUnits", 1) or 1
    CAT = {"land": "Land", "hard": "Hard Costs", "soft": "Soft Costs",
           "fee": "Fees", "financing": "Financing"}
    header = [
        Paragraph("<b>Line Item</b>",    styles["small"]),
        Paragraph("<b>Budget</b>",       styles["small"]),
        Paragraph("<b>Per Unit</b>",     styles["small"]),
    ]
    rows = [header]
    for cat in ["land", "hard", "soft", "fee", "financing"]:
        items = [c for c in deal.costs if c.category == cat]
        if not items: continue
        # Category header
        rows.append([
            Paragraph(f"<b>{CAT[cat].upper()}</b>", styles["small"]),
            Paragraph("", styles["small"]),
            Paragraph("", styles["small"]),
        ])
        for item in items:
            rows.append([
                Paragraph(f"  {item.name}", styles["small"]),
                Paragraph(_fmt(item.amount), styles["small"]),
                Paragraph(_per_unit(item.amount, units), styles["small"]),
            ])

    rows.append([
        Paragraph("<b>TOTAL</b>", styles["bold"]),
        Paragraph(_fmt(model["totalDevCosts"]), styles["mono"]),
        Paragraph(_per_unit(model["totalDevCosts"], units), styles["small"]),
    ])

    cw = [98*mm, 38*mm, 28*mm]
    t = Table(rows, colWidths=cw)
    t.setStyle(TableStyle([
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0), (-1,-1), 2),
        ("BOTTOMPADDING", (0,0), (-1,-1), 2),
        ("LEFTPADDING",   (0,0), (-1,-1), 2),
        ("RIGHTPADDING",  (0,0), (-1,-1), 2),
        ("LINEBELOW",     (0,0), (-1,-2), 0.3, C_BORDER),
        ("LINEABOVE",     (0,-1),(-1,-1), 0.5, C_AMBER),
        ("BACKGROUND",    (0, 0),(-1, 0), C_CARD),
    ]))
    return t

def _partner_table(model: dict, styles):
    header = [
        Paragraph("<b>Partner</b>",    styles["small"]),
        Paragraph("<b>Role</b>",       styles["small"]),
        Paragraph("<b>Equity</b>",     styles["small"]),
        Paragraph("<b>Total Return</b>",styles["small"]),
        Paragraph("<b>ROI</b>",        styles["small"]),
        Paragraph("<b>Ann. ROI</b>",   styles["small"]),
    ]
    rows = [header]
    for p in model.get("partnerReturns", []):
        roi = _pct(p.get("roi")) if p.get("roi") is not None else "—"
        ann = _pct(p.get("annualized")) if p.get("annualized") is not None else "—"
        rows.append([
            Paragraph(p["name"], styles["body"]),
            Paragraph(p["role"].upper(), styles["small"]),
            Paragraph(_pct(p["equityShare"]), styles["small"]),
            Paragraph(_fmt(p["total"]), styles["mono"]),
            Paragraph(roi, styles["small"]),
            Paragraph(ann, styles["small"]),
        ])
    cw = [42*mm, 18*mm, 18*mm, 30*mm, 18*mm, 18*mm]
    t = Table(rows, colWidths=cw)
    t.setStyle(TableStyle([
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING",   (0,0), (-1,-1), 2),
        ("BACKGROUND",    (0, 0),(-1, 0), C_CARD),
        ("LINEBELOW",     (0,0), (-1,-1), 0.3, C_BORDER),
    ]))
    return t

def _stress_table(deal: Deal, styles):
    from engines import run_model as _rm
    scenarios = [
        ("Base Case",   0,     0),
        ("Cost +5%",    0.05,  0),
        ("Cost +10%",   0.10,  0),
        ("Price -5%",   0,    -0.05),
        ("Price -10%",  0,    -0.10),
        ("Worst Case",  0.10, -0.10),
    ]
    header = [
        Paragraph("<b>Scenario</b>",  styles["small"]),
        Paragraph("<b>Net Profit</b>",styles["small"]),
        Paragraph("<b>Margin</b>",    styles["small"]),
        Paragraph("<b>LP ROI</b>",    styles["small"]),
    ]
    rows = [header]
    for s_name, cost_adj, price_adj in scenarios:
        d2 = deal.model_copy(deep=True)
        d2.sensitivity.costAdj  = cost_adj
        d2.sensitivity.priceAdj = price_adj
        m2 = _rm(d2)
        lp = next((p for p in m2["partnerReturns"] if p["role"] == "lp"), None)
        is_base  = s_name == "Base Case"
        is_worst = s_name == "Worst Case"
        st = styles["mono"] if is_base else styles["small"]
        rows.append([
            Paragraph(f"<b>{s_name}</b>" if is_base else s_name, styles["body"]),
            Paragraph(_fmt(m2["netProfit"]), st),
            Paragraph(_pct(m2["margin"]), st),
            Paragraph(_pct(lp["roi"]) if lp and lp.get("roi") is not None else "—", st),
        ])
    cw = [60*mm, 38*mm, 28*mm, 28*mm]
    t = Table(rows, colWidths=cw)
    t.setStyle(TableStyle([
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING",   (0,0), (-1,-1), 2),
        ("BACKGROUND",    (0, 0),(-1, 0), C_CARD),
        ("BACKGROUND",    (0, 1),(-1, 1), colors.HexColor("#052e16")),  # dark green base
        ("BACKGROUND",    (0,-1),(-1,-1), colors.HexColor("#2d0a0a")),  # dark red worst
        ("LINEBELOW",     (0,0), (-1,-1), 0.3, C_BORDER),
    ]))
    return t

def _metrics_banner(model: dict, styles):
    """4-cell dark metrics banner."""
    lp = next((p for p in model.get("partnerReturns", []) if p["role"] == "lp"), None)
    cells = [
        ("NET PROFIT",       _fmt(model["netProfit"])),
        ("NET MARGIN",       _pct(model["margin"])),
        ("PEAK CAPITAL",     _fmt(model["peakCapital"])),
        ("LP ROI",           _pct(lp["roi"]) if lp and lp.get("roi") is not None else "—"),
    ]
    rows = []
    for label, val in cells:
        rows.append([
            Paragraph(label, ParagraphStyle("bl", fontName="Helvetica-Bold", fontSize=7,
                                            textColor=C_STONE5, alignment=TA_CENTER)),
            Paragraph(val,   ParagraphStyle("bv", fontName="Helvetica-Bold", fontSize=16,
                                            textColor=C_AMBER_L, alignment=TA_CENTER, leading=20)),
        ])
    # Rotate to 1 row × 4 cols pair
    header_row = [rows[i][0] for i in range(4)]
    value_row  = [rows[i][1] for i in range(4)]
    t = Table([header_row, value_row], colWidths=[41*mm]*4)
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), C_CARD),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING",   (0,0), (-1,-1), 4),
        ("RIGHTPADDING",  (0,0), (-1,-1), 4),
        ("LINEAFTER",     (0,0), (2,-1), 0.5, C_BORDER),
        ("BOX",           (0,0), (-1,-1), 0.5, C_AMBER),
    ]))
    return t


# ── Page template ─────────────────────────────────────────────────────────────

def _on_page(canvas, doc, deal_name: str):
    canvas.saveState()
    canvas.setFillColor(C_DARK)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    # Header bar
    canvas.setFillColor(C_CARD)
    canvas.rect(0, PAGE_H - 14*mm, PAGE_W, 14*mm, fill=1, stroke=0)
    # MC logo
    canvas.setFillColor(C_AMBER)
    canvas.roundRect(MARGIN, PAGE_H - 11*mm, 8*mm, 8*mm, 1.5*mm, fill=1, stroke=0)
    canvas.setFillColor(C_WHITE)
    canvas.setFont("Helvetica-Bold", 7)
    canvas.drawCentredString(MARGIN + 4*mm, PAGE_H - 7.5*mm, "MC")
    # Deal name
    canvas.setFillColor(C_STONE3)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(MARGIN + 11*mm, PAGE_H - 7.5*mm, deal_name)
    # CONFIDENTIAL
    canvas.setFillColor(C_STONE5)
    canvas.setFont("Helvetica", 6.5)
    canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 7.5*mm, "CONFIDENTIAL")
    # Footer
    canvas.setFillColor(C_STONE5)
    canvas.setFont("Helvetica", 6.5)
    canvas.drawCentredString(PAGE_W/2, 10*mm, f"Mons Civitas Capital  |  {deal_name}  |  Page {doc.page}")
    canvas.line(MARGIN, 14*mm, PAGE_W - MARGIN, 14*mm)
    canvas.restoreState()


# ══════════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

def generate_pdf(deal: Deal, **kwargs) -> bytes:
    model  = run_model(deal)
    styles = _styles()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=18*mm, bottomMargin=20*mm,
    )

    deal_name = deal.name or "Untitled Deal"
    today     = date.today().strftime("%B %d, %Y")
    units     = model.get("totalUnits", 1) or 1

    lp = next((p for p in model.get("partnerReturns", []) if p["role"] == "lp"), None)

    story = []
    SP = Spacer(1, 4*mm)
    SP2 = Spacer(1, 2*mm)

    # ── Cover / Title ─────────────────────────────────────────────────────────
    story.append(Spacer(1, 8*mm))
    story.append(Paragraph(deal_name, styles["title"]))
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph("Executive Summary — Investment Memorandum", styles["subtitle"]))
    story.append(Spacer(1, 1*mm))
    story.append(Paragraph(f"Prepared by Mons Civitas Capital  ·  {today}", styles["date"]))
    story.append(Spacer(1, 5*mm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=C_AMBER))
    story.append(Spacer(1, 5*mm))

    # ── Metrics Banner ────────────────────────────────────────────────────────
    story.append(_metrics_banner(model, styles))
    story.append(SP)

    # ── Project Overview ──────────────────────────────────────────────────────
    story.append(_section(styles, "Project Overview"))
    story.append(SP2)

    DEAL_TYPE_LABELS = {
        "buildToSell": "Build-to-Sell",
        "buildToRent": "Build-to-Rent",
        "valueAdd":    "Value-Add Acquisition",
        "landDev":     "Land Development",
    }
    overview_data = [
        ("Deal Type",   DEAL_TYPE_LABELS.get(deal.dealType, deal.dealType),
         "Location",    deal.location or "—"),
        ("Duration",    f"{deal.duration} months",
         "Total Units", f"{units:,}"),
        ("LTC",         f"{deal.financing.ltc*100:.0f}%",
         "Interest Rate", f"{deal.financing.rate*100:.2f}%"),
        ("Origination", f"{deal.financing.origPts*100:.2f}%",
         "Loan Term",   f"{deal.financing.term} months"),
    ]
    story.append(_two_col(overview_data, styles))
    story.append(SP)

    # ── All-In Economics ──────────────────────────────────────────────────────
    story.append(_section(styles, "All-In Economics"))
    story.append(SP2)
    econ_data = [
        ("Total Revenue",         _fmt(model["totalRevenue"]),
         "Total Dev Costs",       _fmt(model["totalDevCosts"])),
        ("Total Interest",        _fmt(model["totalInterest"]),
         "Origination Fee",       _fmt(model["origFee"])),
        ("Net Profit",            _fmt(model["netProfit"]),
         "Net Margin",            _pct(model["margin"])),
        ("Peak Capital Deployed", _fmt(model["peakCapital"]),
         "Capital Efficiency",    _pct(model["capEfficiency"])),
    ]
    if model.get("irr") is not None:
        econ_data.append(("Project IRR", _pct(model["irr"]), "", ""))
    if model.get("exitValue"):
        econ_data.append(("Exit Value", _fmt(model["exitValue"]), "Stabilized NOI", _fmt(model.get("stabilizedNOI"))))
    story.append(_two_col(econ_data, styles))
    story.append(SP)

    # ── Development Budget ────────────────────────────────────────────────────
    story.append(_section(styles, "Development Budget"))
    story.append(SP2)
    story.append(_budget_table(deal, model, styles))
    story.append(SP)

    # ── Financing Structure ───────────────────────────────────────────────────
    story.append(_section(styles, "Financing Structure"))
    story.append(SP2)
    max_loan = model["totalDevCosts"] * deal.financing.ltc
    fin_data = [
        ("Construction Loan (LTC)", f"{deal.financing.ltc*100:.0f}%",
         "Max Loan Amount",          _fmt(max_loan)),
        ("Annual Interest Rate",    f"{deal.financing.rate*100:.3f}%",
         "Total Interest",           _fmt(model["totalInterest"])),
        ("Origination Points",      f"{deal.financing.origPts*100:.2f}%",
         "Origination Fee",          _fmt(model["origFee"])),
        ("LP Equity (Peak Capital)",_fmt(model["peakCapital"]),
         "Capital Efficiency",       _pct(model["capEfficiency"])),
    ]
    story.append(_two_col(fin_data, styles))
    story.append(SP)

    # ── Partner Returns ───────────────────────────────────────────────────────
    if model.get("partnerReturns"):
        story.append(_section(styles, "Partner Returns & Distribution"))
        story.append(SP2)
        story.append(_partner_table(model, styles))
        story.append(SP)

    # ── Phase Schedule (BTS / LD) ─────────────────────────────────────────────
    if deal.dealType == "buildToSell" and deal.phases:
        story.append(_section(styles, "Development Phase Schedule"))
        story.append(SP2)
        ph_header = [
            Paragraph("<b>Phase</b>",      styles["small"]),
            Paragraph("<b>Units</b>",      styles["small"]),
            Paragraph("<b>Base Price</b>", styles["small"]),
            Paragraph("<b>Close Month</b>",styles["small"]),
            Paragraph("<b>Absorb (mos)</b>",styles["small"]),
        ]
        ph_rows = [ph_header]
        for i, ph in enumerate(deal.phases):
            esc = deal.escalation or 0
            price = ph.basePrice * ((1 + esc) ** i)
            ph_rows.append([
                Paragraph(ph.name,              styles["body"]),
                Paragraph(str(ph.units),        styles["small"]),
                Paragraph(_fmt(price),          styles["small"]),
                Paragraph(str(ph.closeMonth),   styles["small"]),
                Paragraph(str(ph.absorbMonths), styles["small"]),
            ])
        ph_t = Table(ph_rows, colWidths=[50*mm, 22*mm, 32*mm, 26*mm, 26*mm+2*mm])
        ph_t.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,0), C_CARD),
            ("TOPPADDING",    (0,0), (-1,-1), 3),
            ("BOTTOMPADDING", (0,0), (-1,-1), 3),
            ("LEFTPADDING",   (0,0), (-1,-1), 3),
            ("LINEBELOW",     (0,0), (-1,-1), 0.3, C_BORDER),
        ]))
        story.append(ph_t)
        story.append(SP)

    elif deal.dealType == "landDev" and deal.ldPhases:
        story.append(_section(styles, "Phase Schedule"))
        story.append(SP2)
        ph_header = [
            Paragraph("<b>Phase</b>",      styles["small"]),
            Paragraph("<b>Lots</b>",       styles["small"]),
            Paragraph("<b>Lot Price</b>",  styles["small"]),
            Paragraph("<b>Close Month</b>",styles["small"]),
            Paragraph("<b>Absorb (mos)</b>",styles["small"]),
        ]
        ph_rows = [ph_header]
        for i, ph in enumerate(deal.ldPhases):
            esc = deal.lotEscalation or 0
            price = (deal.lotPrice or 0) * ((1 + esc) ** i)
            ph_rows.append([
                Paragraph(ph.name,              styles["body"]),
                Paragraph(str(ph.lots),         styles["small"]),
                Paragraph(_fmt(price),          styles["small"]),
                Paragraph(str(ph.closeMonth),   styles["small"]),
                Paragraph(str(ph.absorbMonths), styles["small"]),
            ])
        ph_t = Table(ph_rows, colWidths=[50*mm, 22*mm, 32*mm, 26*mm, 26*mm+2*mm])
        ph_t.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,0), C_CARD),
            ("TOPPADDING",    (0,0), (-1,-1), 3),
            ("BOTTOMPADDING", (0,0), (-1,-1), 3),
            ("LEFTPADDING",   (0,0), (-1,-1), 3),
            ("LINEBELOW",     (0,0), (-1,-1), 0.3, C_BORDER),
        ]))
        story.append(ph_t)
        story.append(SP)

    # ── Scenario Stress Test ──────────────────────────────────────────────────
    story.append(_section(styles, "Scenario Stress Test"))
    story.append(SP2)
    story.append(_stress_table(deal, styles))
    story.append(SP)

    # ── Confidentiality Footer ────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.3, color=C_BORDER))
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph(
        "This document contains confidential and proprietary information of Mons Civitas Capital. "
        "It is intended solely for the use of the individual or entity to which it is addressed. "
        "Any reproduction or distribution without prior written consent is strictly prohibited.",
        styles["footer"]
    ))

    doc.build(
        story,
        onFirstPage=lambda c, d: _on_page(c, d, deal_name),
        onLaterPages=lambda c, d: _on_page(c, d, deal_name),
    )
    return buf.getvalue()
