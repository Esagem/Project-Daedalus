"""
Value-Add Acquisition financial engine.
"""
from __future__ import annotations
from .common import MonthRow, finish_model
from models.deal import Deal


def run_value_add(deal: Deal) -> dict:
    sens = deal.sensitivity
    reno_months = deal.renoMonths or 12
    current_noi = deal.currentNOI or 0.0
    stabilized_noi = deal.stabilizedNOI or 0.0
    exit_cap = deal.exitCapRate or 0.07

    total_costs = sum(c.amount for c in deal.costs) * (1 + sens.costAdj)

    N = deal.duration
    monthly: list[MonthRow] = [MonthRow(month=m) for m in range(N)]

    for c in deal.costs:
        adj = 1 + sens.costAdj
        for offset in range(c.duration):
            m = c.startMonth + offset
            if m >= N:
                break
            monthly[m].costs += (c.amount * adj) / c.duration

    for m_idx in range(N):
        if m_idx < reno_months:
            monthly[m_idx].revenue = (current_noi / 12) * (1 + sens.priceAdj)
        else:
            monthly[m_idx].revenue = (stabilized_noi / 12) * (1 + sens.priceAdj)

    exit_value = (stabilized_noi * (1 + sens.priceAdj)) / exit_cap if exit_cap else 0.0

    # Add exit proceeds to the last month's revenue
    if N > 0:
        monthly[-1].revenue += exit_value

    total_revenue = sum(m.revenue for m in monthly)

    result = finish_model(deal, monthly, total_revenue, total_costs, 1,
                          terminal_value=exit_value)
    result["exitValue"] = exit_value
    return result
