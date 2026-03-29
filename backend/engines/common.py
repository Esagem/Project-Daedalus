"""
Shared financial engine logic:
  - Loan model (draw / interest / repay)
  - Capital tracking (peak deployed)
  - IRR calculation
  - Partner return calculations (pro-rata + waterfall)
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any
import math
import datetime


# ── Monthly cash-flow row ────────────────────────────────────────────────────

@dataclass
class MonthRow:
    month: int
    revenue: float = 0.0
    costs: float = 0.0

    @property
    def ncf(self) -> float:
        return self.revenue - self.costs


# ── IRR (Newton-Raphson, monthly cash flows) ─────────────────────────────────

def _irr(cash_flows: list[float], guess: float = 0.01, max_iter: int = 1000) -> float | None:
    """
    Monthly IRR via Newton-Raphson. Returns monthly rate or None if no solution.
    To annualize: (1 + monthly_irr)^12 - 1
    """
    rate = guess
    for _ in range(max_iter):
        # Clamp rate so (1+rate)^t never overflows: max monthly rate ~50% is absurd anyway
        rate = max(-0.9999, min(rate, 0.50))
        try:
            npv  = sum(cf / (1 + rate) ** t for t, cf in enumerate(cash_flows))
            dnpv = sum(-t * cf / (1 + rate) ** (t + 1) for t, cf in enumerate(cash_flows))
        except (OverflowError, ZeroDivisionError):
            return None
        if abs(dnpv) < 1e-12:
            return None
        new_rate = rate - npv / dnpv
        if abs(new_rate - rate) < 1e-8:
            return new_rate if -1 < new_rate <= 0.50 else None
        rate = new_rate
    return None


def _annualize(roi: float, duration_months: int) -> float:
    return math.pow(1 + roi, 12 / duration_months) - 1


# ── Loan + capital model ─────────────────────────────────────────────────────

_START = datetime.date(2026, 7, 1)


def finish_model(deal, monthly: list[MonthRow], total_revenue: float,
                 total_dev_costs: float, units: int,
                 terminal_value: float = 0.0) -> dict[str, Any]:
    """
    Apply loan mechanics, compute IRR, and compute partner returns.

    terminal_value: any exit proceeds added at the final month (BTR/VA exit,
                    already included in total_revenue but needed for IRR cash flow).

    CLAUDE.md rules:
    - Interest on drawn balance only: (beg_bal + draw) × rate / 12
    - Draw when NCF < 0, up to (maxLoan − balance)
    - Repay when NCF > 0, up to balance
    - Deployed = cumCosts − cumRev + origFee
    - Peak capital = max(deployed)
    - No values generated beyond deal.duration
    """
    max_loan   = total_dev_costs * deal.financing.ltc
    orig_fee   = max_loan * deal.financing.origPts

    balance        = 0.0
    total_interest = 0.0
    cum_costs      = 0.0
    cum_rev        = 0.0
    peak_capital   = 0.0

    # Equity cash flows for IRR: negative = capital out, positive = capital in
    equity_cfs: list[float] = []

    cash_flow: list[dict] = []

    for i, m in enumerate(monthly):
        cum_costs += m.costs
        cum_rev   += m.revenue

        beg_bal = balance
        draw    = 0.0
        repay   = 0.0

        if m.ncf < 0:
            headroom = max(max_loan - beg_bal, 0.0)
            draw = min(-m.ncf, headroom)

        interest = (beg_bal + draw) * deal.financing.rate / 12
        total_interest += interest

        if m.ncf > 0:
            repay = -min(m.ncf, beg_bal + draw)

        balance = beg_bal + draw + repay

        deployed = cum_costs - cum_rev + orig_fee
        peak_capital = max(peak_capital, deployed)

        # Equity cash flow = NCF minus loan draws (equity funds the shortfall)
        # When NCF < 0 and draw < -NCF → gap funded by equity
        equity_funded = max(-m.ncf - draw, 0.0)
        equity_cf = m.revenue + min(repay, 0) - equity_funded - interest
        equity_cfs.append(equity_cf)

        mo = (start := _START).month - 1 + i
        dt = datetime.date(start.year + mo // 12, mo % 12 + 1, 1)
        label = dt.strftime("%b '%y")

        cash_flow.append({
            "month":    m.month,
            "revenue":  m.revenue,
            "costs":    m.costs,
            "ncf":      m.ncf,
            "begBal":   beg_bal,
            "draw":     draw,
            "interest": interest,
            "repay":    repay,
            "endBal":   balance,
            "cumCosts": cum_costs,
            "cumRev":   cum_rev,
            "deployed": deployed,
            "label":    label,
        })

    net_profit    = total_revenue - total_dev_costs - total_interest - orig_fee
    cap_efficiency = peak_capital / total_dev_costs if total_dev_costs else 0.0
    margin         = net_profit / total_revenue if total_revenue else 0.0

    # Project-level IRR
    # Month 0 equity = -(orig_fee) at minimum; peak deployment drives it
    # Build simple project-level equity CF: -peak at start, net flows, +terminal
    proj_cfs = [-peak_capital] + [m["ncf"] - m["interest"] for m in cash_flow[1:]]
    if proj_cfs:
        proj_cfs[-1] += terminal_value
    monthly_irr = _irr(proj_cfs)
    irr = (math.pow(1 + monthly_irr, 12) - 1) if monthly_irr is not None else None

    partner_returns = calc_partner_returns(
        deal, net_profit, total_interest, orig_fee, peak_capital
    )

    return {
        "totalRevenue":   total_revenue,
        "totalDevCosts":  total_dev_costs,
        "totalInterest":  total_interest,
        "origFee":        orig_fee,
        "netProfit":      net_profit,
        "peakCapital":    peak_capital,
        "capEfficiency":  cap_efficiency,
        "margin":         margin,
        "irr":            irr,
        "profitPerUnit":  net_profit / units if units else 0.0,
        "totalUnits":     units,
        "cashFlow":       cash_flow,
        "partnerReturns": partner_returns,
    }


# ── Partner returns ──────────────────────────────────────────────────────────

def calc_partner_returns(deal, net_profit: float, total_interest: float,
                         orig_fee: float, peak_capital: float) -> list[dict]:
    lps = [p for p in deal.partners if p.role == "lp"]
    gps = [p for p in deal.partners if p.role == "gp"]
    total_lp = sum(p.equityShare for p in lps)
    total_gp = sum(p.equityShare for p in gps)
    fee_costs = sum(c.amount for c in deal.costs if c.category == "fee")

    if deal.waterfall.enabled:
        return _waterfall_returns(deal, net_profit, total_interest, orig_fee,
                                  peak_capital, fee_costs, total_lp, total_gp)

    # ── Simple pro-rata ──────────────────────────────────────────────────────
    results = []
    for p in deal.partners:
        is_lp     = p.role == "lp"
        lp_frac   = p.equityShare / total_lp if (is_lp and total_lp) else 0.0
        gp_frac   = p.equityShare / total_gp if (not is_lp and total_gp) else 0.0

        equity    = net_profit * p.equityShare
        interest  = total_interest * lp_frac
        orig      = orig_fee * lp_frac
        fees      = fee_costs * gp_frac
        total     = equity + interest + orig + fees
        cap_risk  = peak_capital * lp_frac
        roi       = total / cap_risk if cap_risk else None

        results.append({
            **p.model_dump(),
            "equity":       equity,
            "interest":     interest,
            "orig":         orig,
            "fees":         fees,
            "total":        total,
            "capitalAtRisk": cap_risk,
            "roi":          roi,
            "annualized":   _annualize(roi, deal.duration) if roi is not None else None,
        })
    return results


def _waterfall_returns(deal, net_profit, total_interest, orig_fee,
                       peak_capital, fee_costs, total_lp, total_gp) -> list[dict]:
    """
    Multi-tier waterfall distribution.

    Tiers (from deal.waterfall.tiers, processed in order):
      - type 'oc'   : Return of capital to LPs first
      - type 'pref' : Preferred return at prefRate on capital
      - type 'catchup': GP catch-up to a target LP/GP split
      - type 'split': Residual split at lpSplit / gpSplit

    Falls back to simple pref + promote if tiers list is empty/missing.
    """
    wf = deal.waterfall
    tiers = getattr(wf, "tiers", None) or []

    # If no tiers configured, use the simple pref + promote model
    if not tiers:
        pref_amount = peak_capital * (wf.prefRate or 0) * (deal.duration / 12)
        after_pref  = max(net_profit - pref_amount, 0.0)
        promote     = wf.promoteAbovePref or 0.0

        results = []
        for p in deal.partners:
            is_lp   = p.role == "lp"
            lp_frac = p.equityShare / total_lp if (is_lp and total_lp) else 0.0
            gp_frac = p.equityShare / total_gp if (not is_lp and total_gp) else 0.0

            if is_lp:
                equity  = pref_amount * lp_frac + after_pref * (1 - promote) * lp_frac
                total   = equity + total_interest * lp_frac + orig_fee * lp_frac
                cap_risk = peak_capital * lp_frac
                roi     = total / cap_risk if cap_risk else None
                results.append({
                    **p.model_dump(),
                    "equity": equity, "interest": total_interest * lp_frac,
                    "orig": orig_fee * lp_frac, "fees": 0.0,
                    "total": total, "capitalAtRisk": cap_risk,
                    "roi": roi,
                    "annualized": _annualize(roi, deal.duration) if roi else None,
                })
            else:
                equity  = after_pref * promote * gp_frac
                fees    = fee_costs * gp_frac
                total   = equity + fees
                results.append({
                    **p.model_dump(),
                    "equity": equity, "interest": 0.0, "orig": 0.0, "fees": fees,
                    "total": total, "capitalAtRisk": 0.0,
                    "roi": None, "annualized": None,
                })
        return results

    # ── Multi-tier waterfall ─────────────────────────────────────────────────
    # Distribute net_profit through tiers in order.
    # Each partner tracks their running total.
    lp_partners  = [p for p in deal.partners if p.role == "lp"]
    gp_partners  = [p for p in deal.partners if p.role == "gp"]
    lp_alloc     = {p.id: 0.0 for p in deal.partners}
    remaining    = net_profit

    for tier in tiers:
        if remaining <= 0:
            break
        # Support both Pydantic model and plain dict
        t_type = getattr(tier, "type", None) or (tier.get("type", "split") if isinstance(tier, dict) else "split")

        if t_type == "oc":
            oc_pool = min(remaining, peak_capital)
            for p in lp_partners:
                frac = p.equityShare / total_lp if total_lp else 0
                lp_alloc[p.id] += oc_pool * frac
            remaining -= oc_pool

        elif t_type == "pref":
            rate = getattr(tier, "rate", None) or wf.prefRate or 0
            pref_pool = min(remaining, peak_capital * rate * (deal.duration / 12))
            for p in lp_partners:
                frac = p.equityShare / total_lp if total_lp else 0
                lp_alloc[p.id] += pref_pool * frac
            remaining -= pref_pool

        elif t_type == "catchup":
            target_gp_pct = getattr(tier, "gpTarget", None) or (1 - (wf.promoteAbovePref or 0))
            total_distributed = sum(lp_alloc.values())
            catchup_needed = (total_distributed * target_gp_pct / (1 - target_gp_pct)
                              if target_gp_pct < 1 else remaining)
            catchup = min(remaining, catchup_needed)
            for p in gp_partners:
                frac = p.equityShare / total_gp if total_gp else 0
                lp_alloc[p.id] += catchup * frac
            remaining -= catchup

        elif t_type == "split":
            lp_split = getattr(tier, "lpSplit", None) or (1 - (wf.promoteAbovePref or 0))
            gp_split = getattr(tier, "gpSplit", None) or (wf.promoteAbovePref or 0)
            for p in lp_partners:
                frac = p.equityShare / total_lp if total_lp else 0
                lp_alloc[p.id] += remaining * lp_split * frac
            for p in gp_partners:
                frac = p.equityShare / total_gp if total_gp else 0
                lp_alloc[p.id] += remaining * gp_split * frac
            remaining = 0

    results = []
    for p in deal.partners:
        is_lp   = p.role == "lp"
        lp_frac = p.equityShare / total_lp if (is_lp and total_lp) else 0.0
        gp_frac = p.equityShare / total_gp if (not is_lp and total_gp) else 0.0

        equity   = lp_alloc.get(p.id, 0.0)
        interest = total_interest * lp_frac if is_lp else 0.0
        orig     = orig_fee * lp_frac if is_lp else 0.0
        fees     = fee_costs * gp_frac if not is_lp else 0.0
        total    = equity + interest + orig + fees
        cap_risk = peak_capital * lp_frac if is_lp else 0.0
        roi      = total / cap_risk if cap_risk else None

        results.append({
            **p.model_dump(),
            "equity": equity, "interest": interest, "orig": orig, "fees": fees,
            "total": total, "capitalAtRisk": cap_risk,
            "roi": roi,
            "annualized": _annualize(roi, deal.duration) if roi is not None else None,
        })
    return results
