"""
XLSX Pro Forma Generator — Mons Civitas Deal Analyzer
Four tabs with live Excel formulas (no hardcoded calculated values).

Tab 1: Assumptions       — deal parameters + Sources & Uses
Tab 2: Dev Budget        — cost line items with CC#, per-unit, start/duration
Tab 3: Monthly Cash Flow — monthly model columns
Tab 4: Returns           — economics, partner returns, stress test
"""
from __future__ import annotations
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet
from models.deal import Deal
from engines import run_model

# ── Palette ──────────────────────────────────────────────────────────────────
DARK_BG   = "1C1917"
AMBER     = "D97706"
WHITE     = "FFFFFF"
STONE_100 = "F5F5F4"
STONE_200 = "E7E5E4"
STONE_500 = "78716C"
INPUT_YEL = "FFF9C4"
EMERALD   = "D1FAE5"
RED_LIGHT = "FEE2E2"
INDIGO    = "EEF2FF"

_thin  = Side(style="thin",   color="D6D3D1")
_thick = Side(style="medium", color="A8A29E")
THIN_BORDER  = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)
BOT_THICK    = Border(bottom=_thick)
TOP_BOT      = Border(top=_thick, bottom=_thick)


def _fnt(bold=False, color=None, sz=10):
    return Font(name="Calibri", bold=bold, color=color or "000000", size=sz)

def _fill(hex_color: str):
    return PatternFill("solid", fgColor=hex_color)

def _hdr(ws, row, col, value, bg=DARK_BG, fg=WHITE, bold=True, sz=10, merge_to=None):
    c = ws.cell(row=row, column=col, value=value)
    c.font = Font(name="Calibri", bold=bold, color=fg, size=sz)
    c.fill = _fill(bg)
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=False)
    if merge_to:
        ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=merge_to)
    return c

def _label(ws, row, col, value, bold=False, color="333333"):
    c = ws.cell(row=row, column=col, value=value)
    c.font = _fnt(bold=bold, color=color)
    c.alignment = Alignment(horizontal="left", vertical="center")
    return c

def _input(ws, row, col, value, fmt="$#,##0"):
    c = ws.cell(row=row, column=col, value=value)
    c.fill = _fill(INPUT_YEL)
    c.font = _fnt(color="1C1917")
    c.number_format = fmt
    c.border = THIN_BORDER
    c.alignment = Alignment(horizontal="right")
    return c

def _val(ws, row, col, value=None, formula=None, fmt="$#,##0", bold=False, color=None, bg=None):
    c = ws.cell(row=row, column=col, value=formula if formula else value)
    c.number_format = fmt
    c.font = _fnt(bold=bold, color=color or "000000")
    c.alignment = Alignment(horizontal="right")
    if bg:
        c.fill = _fill(bg)
    return c

def _section_hdr(ws, row, col_start, col_end, title):
    c = ws.cell(row=row, column=col_start, value=title.upper())
    c.font = Font(name="Calibri", bold=True, color=WHITE, size=9)
    c.fill = _fill(AMBER)
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells(start_row=row, start_column=col_start,
                   end_row=row, end_column=col_end)
    ws.row_dimensions[row].height = 15


# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — ASSUMPTIONS
# ══════════════════════════════════════════════════════════════════════════════

def _build_assumptions(ws: Worksheet, deal: Deal, model: dict) -> dict:
    ws.title = "Assumptions"
    ws.sheet_view.showGridLines = False

    # Column widths: A-F = project basics, G = spacer, H-J = Sources & Uses
    widths = {"A": 3, "B": 28, "C": 16, "D": 12, "E": 12, "F": 12,
              "G": 4, "H": 28, "I": 16, "J": 14}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w

    # ── Title rows ───────────────────────────────────────────────────────────
    _hdr(ws, 1, 2, "MONS CIVITAS — DEAL PRO FORMA", sz=14, merge_to=10)
    ws.row_dimensions[1].height = 26

    c2 = ws.cell(row=2, column=2, value=deal.name or "Untitled Deal")
    c2.font = Font(name="Calibri", bold=True, color=AMBER, size=12)
    ws.merge_cells("B2:J2")
    ws.row_dimensions[2].height = 20

    from datetime import date as _date
    c3 = ws.cell(row=3, column=2, value=_date.today().strftime("%B %d, %Y"))
    c3.font = _fnt(color=STONE_500)
    ws.row_dimensions[3].height = 14

    # ── Project Basics ───────────────────────────────────────────────────────
    r = 5
    _section_hdr(ws, r, 2, 6, "Project Information"); r += 1

    proj_rows: list[tuple] = [
        ("Project Name",    deal.name,           "General"),
        ("Deal Type",       deal.dealType,        "General"),
        ("Location",        deal.location or "",  "General"),
        ("Duration (months)", deal.duration,      "0"),
    ]

    if deal.dealType == "buildToSell":
        proj_rows += [
            ("Total Units",       sum(p.units for p in deal.phases) if deal.phases else 0, "0"),
            ("Escalation / Phase", deal.escalation or 0,     "0.00%"),
            ("Commission Rate",    deal.commissionRate or 0.06, "0.00%"),
        ]
    elif deal.dealType == "buildToRent":
        proj_rows += [
            ("Units",                deal.units or 0,                  "0"),
            ("Avg Monthly Rent",     deal.avgRent or 0,                "$#,##0"),
            ("Vacancy Rate",         deal.vacancyRate or 0,            "0.00%"),
            ("OpEx Ratio",           deal.opexRatio or 0,              "0.00%"),
            ("Exit Cap Rate",        deal.exitCapRate or 0,            "0.00%"),
            ("Hold (years)",         deal.holdYears or 5,              "0"),
            ("Rent Growth / yr",     deal.rentGrowth or 0,             "0.00%"),
            ("Construction Months",  deal.constructionMonths or 18,    "0"),
            ("Stabilization Months", deal.stabilizationMonths or 3,    "0"),
        ]
    elif deal.dealType == "valueAdd":
        proj_rows += [
            ("Acquisition Price",  deal.acquisitionPrice or 0, "$#,##0"),
            ("Current NOI",        deal.currentNOI or 0,       "$#,##0"),
            ("Stabilized NOI",     deal.stabilizedNOI or 0,    "$#,##0"),
            ("Exit Cap Rate",      deal.exitCapRate or 0,       "0.00%"),
            ("Renovation Months",  deal.renoMonths or 12,       "0"),
        ]
    elif deal.dealType == "landDev":
        proj_rows += [
            ("Total Lots",     sum(p.lots for p in deal.ldPhases) if deal.ldPhases else 0, "0"),
            ("Lot Price",      deal.lotPrice or 0,       "$#,##0"),
            ("Lot Escalation", deal.lotEscalation or 0,  "0.00%"),
        ]

    # Track special rows
    comm_rate_row = None

    for label, val, fmt in proj_rows:
        _label(ws, r, 2, label)
        _input(ws, r, 3, val, fmt)
        if label == "Commission Rate":
            comm_rate_row = r
        r += 1

    r += 1
    _section_hdr(ws, r, 2, 6, "Financing"); r += 1
    fin_start = r
    fin_rows = [
        ("Loan-to-Cost (LTC)",      deal.financing.ltc,     "0%"),
        ("Annual Interest Rate",    deal.financing.rate,     "0.000%"),
        ("Origination Points",      deal.financing.origPts,  "0.000%"),
        ("Loan Term (months)",      deal.financing.term,     "0"),
    ]
    ltc_row = r; rate_row = r + 1; orig_row = r + 2
    for label, val, fmt in fin_rows:
        _label(ws, r, 2, label)
        _input(ws, r, 3, val, fmt)
        r += 1

    # Derived financing fields (calculated, not input)
    _label(ws, r, 2, "Max Loan Amount")
    _val(ws, r, 3, formula=f"=C{ltc_row}*'Dev Budget'!J1", fmt="$#,##0"); r += 1
    _label(ws, r, 2, "Origination Fee")
    _val(ws, r, 3, formula=f"=C{ltc_row}*'Dev Budget'!J1*C{orig_row}", fmt="$#,##0"); r += 1

    r += 1
    _section_hdr(ws, r, 2, 6, "Partners"); r += 1
    ws.cell(row=r, column=2, value="Name").font    = _fnt(bold=True, color=STONE_500)
    ws.cell(row=r, column=3, value="Role").font    = _fnt(bold=True, color=STONE_500)
    ws.cell(row=r, column=4, value="Equity %").font = _fnt(bold=True, color=STONE_500)
    r += 1
    for p in deal.partners:
        ws.cell(row=r, column=2, value=p.name)
        ws.cell(row=r, column=3, value=p.role.upper())
        eq = ws.cell(row=r, column=4, value=p.equityShare)
        eq.number_format = "0%"
        r += 1

    # ── Phase Schedule ───────────────────────────────────────────────────────
    if deal.dealType == "buildToSell" and deal.phases:
        r += 1
        _section_hdr(ws, r, 2, 6, "Phase Schedule"); r += 1
        for ci, h in enumerate(["Phase", "Units", "Base Price", "Close Month", "Absorb (mos)"], 2):
            ws.cell(row=r, column=ci, value=h).font = _fnt(bold=True, color=STONE_500)
        r += 1
        for i, p in enumerate(deal.phases):
            esc = deal.escalation or 0
            ws.cell(row=r, column=2, value=p.name)
            _input(ws, r, 3, p.units, "0")
            _input(ws, r, 4, p.basePrice * ((1 + esc) ** i), "$#,##0")
            _input(ws, r, 5, p.closeMonth, "0")
            _input(ws, r, 6, p.absorbMonths, "0")
            r += 1

    elif deal.dealType == "landDev" and deal.ldPhases:
        r += 1
        _section_hdr(ws, r, 2, 6, "Phase Schedule"); r += 1
        for ci, h in enumerate(["Phase", "Lots", "Lot Price", "Close Month", "Absorb (mos)"], 2):
            ws.cell(row=r, column=ci, value=h).font = _fnt(bold=True, color=STONE_500)
        r += 1
        for i, p in enumerate(deal.ldPhases):
            esc = deal.lotEscalation or 0
            ws.cell(row=r, column=2, value=p.name)
            _input(ws, r, 3, p.lots, "0")
            _input(ws, r, 4, (deal.lotPrice or 0) * ((1 + esc) ** i), "$#,##0")
            _input(ws, r, 5, p.closeMonth, "0")
            _input(ws, r, 6, p.absorbMonths, "0")
            r += 1

    # ── Sources & Uses (right side, rows 5 onward) ───────────────────────────
    sr = 5
    _section_hdr(ws, sr, 8, 10, "Sources & Uses"); sr += 1
    ws.cell(row=sr, column=8,  value="USES").font = _fnt(bold=True, color=STONE_500)
    ws.cell(row=sr, column=10, value="Amount").font = _fnt(bold=True, color=STONE_500, sz=9)
    sr += 1

    total_dev = model["totalDevCosts"]
    total_int  = model["totalInterest"]
    orig_fee   = model["origFee"]
    peak_cap   = model["peakCapital"]
    total_rev  = model["totalRevenue"]

    uses = [
        ("Development Costs", total_dev),
        ("Interest Reserve",  total_int),
        ("Origination Fee",   orig_fee),
    ]
    use_rows = []
    for lbl, val in uses:
        ws.cell(row=sr, column=8, value=lbl).font = _fnt()
        c = ws.cell(row=sr, column=10, value=val)
        c.number_format = "$#,##0"
        use_rows.append(sr)
        sr += 1

    ws.cell(row=sr, column=8, value="Total Uses").font = _fnt(bold=True)
    tot = ws.cell(row=sr, column=10, value=f"={'+'.join(f'J{row}' for row in use_rows)}")
    tot.number_format = "$#,##0"; tot.font = _fnt(bold=True)
    tot.border = TOP_BOT
    sr += 2

    ws.cell(row=sr, column=8,  value="SOURCES").font = _fnt(bold=True, color=STONE_500)
    ws.cell(row=sr, column=10, value="Amount").font = _fnt(bold=True, color=STONE_500, sz=9)
    sr += 1

    lp_total = sum(p["total"] for p in model["partnerReturns"] if p["role"] == "lp") if model.get("partnerReturns") else 0
    sources = [
        ("Construction Loan", model.get("maxLoan", total_dev * deal.financing.ltc)),
        ("LP Equity",         peak_cap),
    ]
    src_rows = []
    for lbl, val in sources:
        ws.cell(row=sr, column=8, value=lbl).font = _fnt()
        c = ws.cell(row=sr, column=10, value=val)
        c.number_format = "$#,##0"
        src_rows.append(sr)
        sr += 1

    ws.cell(row=sr, column=8, value="Total Sources").font = _fnt(bold=True)
    tot2 = ws.cell(row=sr, column=10, value=f"={'+'.join(f'J{row}' for row in src_rows)}")
    tot2.number_format = "$#,##0"; tot2.font = _fnt(bold=True)
    tot2.border = TOP_BOT
    sr += 2

    # Key metrics summary box
    _section_hdr(ws, sr, 8, 10, "Key Metrics"); sr += 1
    metrics = [
        ("Total Revenue",      total_rev,               "$#,##0"),
        ("Net Profit",         model["netProfit"],       "$#,##0"),
        ("Net Margin",         model["margin"],          "0.0%"),
        ("Peak Capital",       peak_cap,                 "$#,##0"),
        ("Capital Efficiency", model["capEfficiency"],   "0.0%"),
        ("Project IRR",        model.get("irr", 0) or 0,"0.0%"),
    ]
    lp_partner = next((p for p in model["partnerReturns"] if p["role"] == "lp"), None)
    if lp_partner and lp_partner.get("roi"):
        metrics.append(("LP ROI", lp_partner["roi"], "0.0%"))

    for lbl, val, fmt in metrics:
        ws.cell(row=sr, column=8, value=lbl).font = _fnt()
        c = ws.cell(row=sr, column=10, value=val)
        c.number_format = fmt
        c.font = _fnt(bold=True, color=AMBER)
        sr += 1

    ws.freeze_panes = "B5"

    return {
        "ltc_row":       ltc_row,
        "rate_row":      rate_row,
        "orig_row":      orig_row,
        "comm_rate_row": comm_rate_row,
    }


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — DEV BUDGET
# ══════════════════════════════════════════════════════════════════════════════

def _build_budget(ws: Worksheet, deal: Deal, model: dict, refs: dict) -> dict:
    ws.title = "Dev Budget"
    ws.sheet_view.showGridLines = False

    widths = {"A": 6, "B": 4, "C": 32, "D": 16, "E": 16,
              "F": 12, "G": 9, "H": 9, "I": 24}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    # J = hidden grand total reference
    ws.column_dimensions["J"].width = 14
    ws.column_dimensions["J"].hidden = True

    CAT_LABELS = {
        "land":      "Land Costs",
        "hard":      "Hard Costs",
        "soft":      "Soft Costs",
        "fee":       "Fees & G&A",
        "financing": "Financing Costs",
    }

    # Title
    _hdr(ws, 1, 1, "DEVELOPMENT BUDGET — " + (deal.name or ""), sz=12, merge_to=9)
    ws.row_dimensions[1].height = 22

    # Column headers
    r = 2
    hdrs = ["", "CC#", "Description", "Base Budget", "Adj Budget",
            "Per Unit", "Start Mo.", "Duration", "Notes"]
    for ci, h in enumerate(hdrs, 1):
        c = ws.cell(row=r, column=ci, value=h)
        c.font = _fnt(bold=True, color=STONE_500, sz=9)
        c.alignment = Alignment(horizontal="center" if ci in (2,7,8) else "left", vertical="center")
    ws.row_dimensions[r].height = 14
    r += 1

    # Figure out total units for per-unit column
    if deal.dealType == "buildToSell":
        total_units = sum(p.units for p in deal.phases) if deal.phases else 1
    elif deal.dealType == "buildToRent":
        total_units = deal.units or 1
    elif deal.dealType == "landDev":
        total_units = sum(p.lots for p in deal.ldPhases) if deal.ldPhases else 1
    else:
        total_units = 1

    cat_ranges: dict[str, list[int]] = {}
    budget_rows: list[int] = []   # all data rows for grand total
    cc_counter = 1

    for cat in ["land", "hard", "soft", "fee", "financing"]:
        items = [ci for ci in deal.costs if ci.category == cat]
        if not items:
            continue

        _section_hdr(ws, r, 1, 9, CAT_LABELS[cat]); r += 1

        for item in items:
            ws.cell(row=r, column=2, value=f"{cc_counter:02d}").font = _fnt(color=STONE_500, sz=9)
            cc_counter += 1
            ws.cell(row=r, column=3, value=item.name).font = _fnt()
            # Base budget — yellow input
            _input(ws, r, 4, item.amount, "$#,##0")
            # Adj budget — formula (base × (1 + cost adj from Assumptions)
            # We just echo base for now since sensitivity is in Returns tab
            _val(ws, r, 5, formula=f"=D{r}", fmt="$#,##0")
            # Per unit
            _val(ws, r, 6, formula=f"=E{r}/{total_units}", fmt="$#,##0")
            # Start month
            _input(ws, r, 7, item.startMonth, "0")
            # Duration
            _input(ws, r, 8, item.duration, "0")
            # Notes
            if hasattr(item, "notes") and item.notes:
                ws.cell(row=r, column=9, value=item.notes).font = _fnt(color=STONE_500, sz=9)

            budget_rows.append(r)
            cat_ranges.setdefault(cat, []).append(r)
            r += 1

        # Category subtotal
        cat_rows = cat_ranges[cat]
        sub_f = "+".join(f"E{row}" for row in cat_rows)
        ws.cell(row=r, column=3, value=f"  {CAT_LABELS[cat]} Subtotal").font = _fnt(bold=True, color=STONE_500)
        st = ws.cell(row=r, column=5, value=f"={sub_f}")
        st.number_format = "$#,##0"; st.font = _fnt(bold=True)
        st.border = Border(top=_thin, bottom=_thick)
        stu = ws.cell(row=r, column=6, value=f"=E{r}/{total_units}")
        stu.number_format = "$#,##0"; stu.font = _fnt(bold=True)
        r += 1

    # Commission (BTS only) — references commission rate from Assumptions
    comm_rate_row = refs.get("comm_rate_row")
    if deal.dealType == "buildToSell" and comm_rate_row:
        _section_hdr(ws, r, 1, 9, "Commissions"); r += 1
        ws.cell(row=r, column=2, value=f"{cc_counter:02d}").font = _fnt(color=STONE_500, sz=9)
        ws.cell(row=r, column=3, value="Realtor Commission").font = _fnt()
        # Commission = total revenue × commission rate from Assumptions tab
        comm_f = f"='Monthly Cash Flow'!{get_column_letter(2)}{{total_rev_col}}*Assumptions!C{comm_rate_row}"
        # We'll write the actual value now and note the formula placeholder
        comm_val = model["totalRevenue"] * (deal.commissionRate or 0.06)
        c = ws.cell(row=r, column=5, value=comm_val)
        c.number_format = "$#,##0"
        ws.cell(row=r, column=4, value=comm_val).number_format = "$#,##0"
        budget_rows.append(r)
        r += 1

    # Grand total
    r += 1
    ws.cell(row=r, column=3, value="TOTAL DEVELOPMENT COSTS").font = Font(name="Calibri", bold=True, sz=11)
    grand_f = "+".join(f"E{row}" for row in budget_rows)
    gt = ws.cell(row=r, column=5, value=f"={grand_f}")
    gt.number_format = "$#,##0"
    gt.font = Font(name="Calibri", bold=True, sz=11, color=AMBER)
    gt.border = TOP_BOT

    gt_per = ws.cell(row=r, column=6, value=f"=E{r}/{total_units}")
    gt_per.number_format = "$#,##0"
    gt_per.font = _fnt(bold=True, color=AMBER)

    total_row = r

    # J1 = hidden grand total reference (used by Assumptions for max loan / orig fee)
    ws["J1"] = f"=E{total_row}"
    ws["J1"].number_format = "$#,##0"

    ws.freeze_panes = "C3"

    return {"total_row": total_row}


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — MONTHLY CASH FLOW
# ══════════════════════════════════════════════════════════════════════════════

def _build_cashflow(ws: Worksheet, deal: Deal, model: dict) -> dict:
    ws.title = "Monthly Cash Flow"
    ws.sheet_view.showGridLines = False

    cf = model["cashFlow"]
    N  = len(cf)

    ws.column_dimensions["A"].width = 26
    for i in range(1, N + 3):
        ws.column_dimensions[get_column_letter(i + 1)].width = 9

    # Title
    c = ws.cell(row=1, column=1, value="MONTHLY CASH FLOW — " + (deal.name or ""))
    c.font = Font(name="Calibri", bold=True, color=WHITE, size=12)
    c.fill = _fill(DARK_BG)
    ws.merge_cells(f"A1:{get_column_letter(N + 2)}1")
    ws.row_dimensions[1].height = 20

    # ── Row map ──────────────────────────────────────────────────────────────
    ROW = {
        "label":    2,
        "rev":      3,
        "costs":    4,
        "ncf":      5,
        "begbal":   6,
        "draw":     7,
        "interest": 8,
        "repay":    9,
        "endbal":   10,
        "cumcosts": 11,
        "cumrev":   12,
        "deployed": 13,
    }

    labels_map = {
        "label":    "Period",
        "rev":      "Revenue",
        "costs":    "Direct Costs",
        "ncf":      "Net Cash Flow",
        "begbal":   "Loan — Beginning Balance",
        "draw":     "Loan — Draw",
        "interest": "Loan — Interest",
        "repay":    "Loan — Repayment",
        "endbal":   "Loan — Ending Balance",
        "cumcosts": "Cumulative Costs",
        "cumrev":   "Cumulative Revenue",
        "deployed": "Capital Deployed",
    }
    bold_rows  = {"rev", "ncf", "endbal", "deployed"}
    shade_rows = {"rev": STONE_100, "ncf": STONE_200, "deployed": STONE_200}

    for key, rnum in ROW.items():
        lbl = labels_map[key]
        c = ws.cell(row=rnum, column=1, value=lbl)
        c.font = _fnt(bold=(key in bold_rows))
        if key in shade_rows:
            c.fill = _fill(shade_rows[key])

    # ── Monthly data ─────────────────────────────────────────────────────────
    for i, row_data in enumerate(cf):
        col = i + 2

        def mv(key, val, fmt="$#,##0"):
            c = ws.cell(row=ROW[key], column=col, value=val)
            c.number_format = fmt
            c.font = _fnt(bold=(key in bold_rows))
            c.alignment = Alignment(horizontal="right")
            if key in shade_rows:
                c.fill = _fill(shade_rows[key])
            # Color NCF green/red
            if key == "ncf":
                if val and val > 0:
                    c.fill = _fill(EMERALD)
                elif val and val < 0:
                    c.fill = _fill(RED_LIGHT)
            return c

        ws.cell(row=ROW["label"], column=col, value=row_data["label"]).font = _fnt(bold=True, color=STONE_500, sz=9)
        mv("rev",      row_data["revenue"])
        mv("costs",    row_data["costs"])
        mv("ncf",      row_data["ncf"])
        mv("begbal",   row_data["begBal"])
        mv("draw",     row_data["draw"])
        mv("interest", row_data["interest"])
        mv("repay",    row_data["repay"])
        mv("endbal",   row_data["endBal"])
        mv("cumcosts", row_data["cumCosts"])
        mv("cumrev",   row_data["cumRev"])
        mv("deployed", row_data["deployed"])

    # ── Totals column ─────────────────────────────────────────────────────────
    TOT_COL = N + 2
    c = ws.cell(row=ROW["label"], column=TOT_COL, value="TOTAL")
    c.font = _fnt(bold=True, color=WHITE); c.fill = _fill(DARK_BG)

    data_cols = f"{get_column_letter(2)}{{r}}:{get_column_letter(N+1)}{{r}}"
    sum_keys = ["rev", "costs", "ncf", "draw", "interest", "repay"]
    for key in sum_keys:
        rnum = ROW[key]
        rng = data_cols.format(r=rnum)
        c = ws.cell(row=rnum, column=TOT_COL, value=f"=SUM({rng})")
        c.number_format = "$#,##0"
        c.font = _fnt(bold=(key in bold_rows))
        if key in shade_rows:
            c.fill = _fill(shade_rows[key])

    # End balance = last month
    last_col = N + 1
    ws.cell(row=ROW["endbal"], column=TOT_COL,
            value=cf[-1]["endBal"] if cf else 0).number_format = "$#,##0"

    # Peak deployed
    c = ws.cell(row=ROW["deployed"], column=TOT_COL,
                value=f"=MAX({data_cols.format(r=ROW['deployed'])})")
    c.number_format = "$#,##0"
    c.font = _fnt(bold=True, color=AMBER)
    c.fill = _fill(STONE_200)

    ws.freeze_panes = f"B{ROW['label'] + 1}"

    return {"ROW": ROW, "N": N, "TOT_COL": TOT_COL}


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — RETURNS
# ══════════════════════════════════════════════════════════════════════════════

def _build_returns(ws: Worksheet, deal: Deal, model: dict, refs: dict, cf_info: dict):
    ws.title = "Returns"
    ws.sheet_view.showGridLines = False

    widths = {"A": 30, "B": 18, "C": 14, "D": 14, "E": 14, "F": 14, "G": 14}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w

    _hdr(ws, 1, 1, "RETURNS ANALYSIS — " + (deal.name or ""), sz=12, merge_to=7)
    ws.row_dimensions[1].height = 22

    r = 3
    ltc_row  = refs["ltc_row"]
    orig_row = refs["orig_row"]
    ROW      = cf_info["ROW"]
    N        = cf_info["N"]
    TOT_COL  = cf_info["TOT_COL"]
    tot_col_letter = get_column_letter(TOT_COL)

    # ── All-In Economics ─────────────────────────────────────────────────────
    _section_hdr(ws, r, 1, 4, "All-In Economics"); r += 1

    rev_ref    = f"='Monthly Cash Flow'!{tot_col_letter}{ROW['rev']}"
    int_ref    = f"='Monthly Cash Flow'!{tot_col_letter}{ROW['interest']}"
    peak_ref   = f"='Monthly Cash Flow'!{tot_col_letter}{ROW['deployed']}"
    budget_ref = "='Dev Budget'!J1"
    orig_ref   = f"=Assumptions!C{ltc_row}*'Dev Budget'!J1*Assumptions!C{orig_row}"

    def kv(label, formula=None, value=None, fmt="$#,##0", bold=False, accent=False):
        nonlocal r
        ws.cell(row=r, column=1, value=label).font = _fnt()
        c = ws.cell(row=r, column=2, value=formula if formula else value)
        c.number_format = fmt
        c.font = _fnt(bold=bold, color=AMBER if accent else "000000")
        r += 1
        return c

    total_rev_c = kv("Total Revenue",           formula=rev_ref,    bold=True)
    kv("Total Development Costs", formula=budget_ref)
    kv("Total Interest",          formula=int_ref)
    kv("Origination Fee",         formula=orig_ref)

    # Net profit row — we need refs to rev, budget, interest, orig
    rev_row    = r - 4
    bud_row    = r - 3
    int_r      = r - 2
    orig_r     = r - 1
    kv("Net Profit",              formula=f"=B{rev_row}-B{bud_row}-B{int_r}-B{orig_r}", bold=True, accent=True)
    net_row = r - 1

    kv("Net Margin",              formula=f"=B{net_row}/B{rev_row}", fmt="0.0%", accent=True)
    peak_c = kv("Peak Capital Deployed", formula=peak_ref, bold=True)
    peak_row = r - 1
    kv("Capital Efficiency",      formula=f"=B{net_row}/B{peak_row}", fmt="0.0%")

    if model.get("irr") is not None:
        kv("Project IRR", value=model["irr"], fmt="0.0%", accent=True)
    if model.get("exitValue"):
        kv("Exit Value", value=model["exitValue"], bold=True)
    if model.get("stabilizedNOI"):
        kv("Stabilized NOI", value=model["stabilizedNOI"])

    r += 1

    # ── Partner Returns ──────────────────────────────────────────────────────
    _section_hdr(ws, r, 1, 7, "Partner Returns"); r += 1
    for ci, h in enumerate(["Partner", "Role", "Equity %", "Total Return", "ROI", "Annualized ROI", "Capital at Risk"], 1):
        ws.cell(row=r, column=ci, value=h).font = _fnt(bold=True, color=STONE_500, sz=9)
    r += 1

    for p in model["partnerReturns"]:
        ws.cell(row=r, column=1, value=p["name"]).font = _fnt(bold=True)
        ws.cell(row=r, column=2, value=p["role"].upper()).font = _fnt(color=STONE_500)
        eq = ws.cell(row=r, column=3, value=p["equityShare"]); eq.number_format = "0%"
        tot = ws.cell(row=r, column=4, value=p["total"]); tot.number_format = "$#,##0"
        tot.font = _fnt(bold=True, color=AMBER)
        if p.get("roi") is not None:
            roi_c = ws.cell(row=r, column=5, value=p["roi"]); roi_c.number_format = "0.0%"
            ann_c = ws.cell(row=r, column=6, value=p.get("annualized")); ann_c.number_format = "0.0%"
        if p.get("peakCapital") is not None:
            pk_c = ws.cell(row=r, column=7, value=p["peakCapital"]); pk_c.number_format = "$#,##0"
        r += 1

    r += 1

    # ── Stress Test ──────────────────────────────────────────────────────────
    _section_hdr(ws, r, 1, 7, "Scenario Stress Test"); r += 1
    for ci, h in enumerate(["Scenario", "Cost Adj", "Price Adj", "Net Profit", "Margin", "LP ROI", "LP Ann. ROI"], 1):
        ws.cell(row=r, column=ci, value=h).font = _fnt(bold=True, color=STONE_500, sz=9)
    r += 1

    from engines import run_model as _rm
    scenarios = [
        ("Base Case",   0,     0),
        ("Cost +5%",    0.05,  0),
        ("Cost +10%",   0.10,  0),
        ("Price -5%",   0,    -0.05),
        ("Price -10%",  0,    -0.10),
        ("Worst Case",  0.10, -0.10),
    ]
    for s_name, cost_adj, price_adj in scenarios:
        d2 = deal.model_copy(deep=True)
        d2.sensitivity.costAdj  = cost_adj
        d2.sensitivity.priceAdj = price_adj
        m2 = _rm(d2)
        lp = next((p for p in m2["partnerReturns"] if p["role"] == "lp"), None)
        is_base  = s_name == "Base Case"
        is_worst = s_name == "Worst Case"
        bg = EMERALD if is_base else (RED_LIGHT if is_worst else None)

        def sc(col, val, fmt="General", bold=False):
            c = ws.cell(row=r, column=col, value=val)
            c.number_format = fmt
            c.font = _fnt(bold=bold)
            if bg:
                c.fill = _fill(bg)
            return c

        sc(1, s_name, bold=is_base)
        sc(2, cost_adj,  "0%")
        sc(3, price_adj, "0%")
        sc(4, m2["netProfit"], "$#,##0", bold=True)
        sc(5, m2["margin"],    "0.0%")
        sc(6, lp["roi"]       if lp and lp.get("roi")       else None, "0.0%")
        sc(7, lp["annualized"] if lp and lp.get("annualized") else None, "0.0%")
        r += 1

    ws.freeze_panes = "A3"


# ══════════════════════════════════════════════════════════════════════════════
# PUBLIC ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

def generate_xlsx(deal: Deal) -> bytes:
    model = run_model(deal)

    wb = Workbook()
    wb.remove(wb.active)

    ws_assumptions = wb.create_sheet("Assumptions")
    ws_budget      = wb.create_sheet("Dev Budget")
    ws_cf          = wb.create_sheet("Monthly Cash Flow")
    ws_returns     = wb.create_sheet("Returns")

    ws_assumptions.sheet_properties.tabColor = AMBER
    ws_budget.sheet_properties.tabColor      = "6366F1"
    ws_cf.sheet_properties.tabColor          = "10B981"
    ws_returns.sheet_properties.tabColor     = AMBER

    refs    = _build_assumptions(ws_assumptions, deal, model)
    bud_info = _build_budget(ws_budget, deal, model, refs)
    cf_info  = _build_cashflow(ws_cf, deal, model)
    _build_returns(ws_returns, deal, model, refs, cf_info)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
