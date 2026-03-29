"""
Build-to-Rent financial engine.

Construction phase  → costs only, no revenue.
Stabilization ramp  → revenue ramps linearly from 0% to target occupancy
                      over stabilizationMonths after construction completes.
Hold phase          → stabilized revenue at growing occupancy.
Exit                → stabilizedNOI / exitCapRate added as terminal value.
"""
from __future__ import annotations
from .common import MonthRow, finish_model
from models.deal import Deal


def run_build_to_rent(deal: Deal) -> dict:
    sens           = deal.sensitivity
    constr_end     = deal.constructionMonths or 18
    stab_months    = deal.stabilizationMonths or 3
    hold_years     = deal.holdYears or 5
    rent_growth    = deal.rentGrowth or 0.03
    vacancy        = deal.vacancyRate or 0.05
    opex           = deal.opexRatio or 0.40
    units          = deal.units or 0
    avg_rent       = deal.avgRent or 0.0
    exit_cap       = deal.exitCapRate or 0.065

    total_costs = sum(c.amount for c in deal.costs) * (1 + sens.costAdj)

    N = deal.duration
    monthly: list[MonthRow] = [MonthRow(month=m) for m in range(N)]

    # Spread cost items
    for c in deal.costs:
        adj = 1 + sens.costAdj
        for offset in range(c.duration):
            m = c.startMonth + offset
            if m >= N:
                break
            monthly[m].costs += (c.amount * adj) / c.duration

    # Revenue: ramp then hold
    stab_end = constr_end + stab_months
    for m_idx in range(N):
        if m_idx < constr_end:
            continue  # construction — no revenue

        years_since_stab = max(m_idx - stab_end, 0) / 12
        base_monthly = (
            units * avg_rent
            * ((1 + rent_growth) ** years_since_stab)
            * (1 + sens.priceAdj)
        )

        if m_idx < stab_end:
            # Linear ramp-up during stabilization
            ramp = (m_idx - constr_end + 1) / stab_months
            occ = ramp * (1 - vacancy)
        else:
            occ = 1 - vacancy

        gross   = base_monthly * occ
        monthly[m_idx].revenue  = gross
        monthly[m_idx].costs   += gross * opex

    # Exit value at end of hold period
    stab_noi = (
        units * avg_rent * 12
        * (1 - vacancy) * (1 - opex)
        * ((1 + rent_growth) ** max(hold_years - 1, 0))
        * (1 + sens.priceAdj)
    )
    exit_value  = stab_noi / exit_cap if exit_cap else 0.0

    # Add exit proceeds to the last month's revenue
    if N > 0:
        monthly[-1].revenue += exit_value

    total_revenue = sum(m.revenue for m in monthly)

    result = finish_model(
        deal, monthly, total_revenue, total_costs, units,
        terminal_value=exit_value,
    )
    result["exitValue"]      = exit_value
    result["stabilizedNOI"]  = stab_noi
    result["holdCashFlow"]   = sum(m.ncf for m in monthly if m.revenue > 0)
    return result
