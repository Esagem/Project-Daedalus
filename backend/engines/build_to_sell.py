"""
Build-to-Sell financial engine.

Validated against the Farmville reference deal (68-lot townhome, Alabama).

Revenue rules:
  - Phase price = basePrice × (1 + escalation)^phaseIndex
  - Revenue distributes evenly across absorbMonths; remainder goes in final month
  - Commission (default 6%) hits in same months as revenue, as % of actual revenue

Cost rules:
  - Each cost item spreads evenly over its duration starting at startMonth
  - duration=1 items are lump sums

Loan rules: see engines/common.py → finish_model
"""
from __future__ import annotations
from .common import MonthRow, finish_model
from models.deal import Deal


def run_build_to_sell(deal: Deal) -> dict:
    esc = deal.escalation or 0.0
    comm = deal.commissionRate or 0.06
    sens = deal.sensitivity
    phases = deal.phases or []

    # Compute per-phase escalated price and total revenue
    priced_phases = []
    for i, p in enumerate(phases):
        price = p.basePrice * ((1 + esc) ** i)
        revenue = p.units * price * (1 + sens.priceAdj)
        priced_phases.append({**p.model_dump(), "price": price, "revenue": revenue})

    total_units = sum(p["units"] for p in priced_phases)
    total_revenue = sum(p["revenue"] for p in priced_phases)
    commission_total = total_revenue * comm
    per_unit_costs = sum(
        p["units"] * p["hardCostPerUnit"]
        for p in priced_phases
        if p.get("hardCostPerUnit") is not None
    )
    total_dev_costs = (
        sum(c.amount for c in deal.costs) * (1 + sens.costAdj)
        + commission_total
        + per_unit_costs * (1 + sens.costAdj)
    )

    N = deal.duration
    monthly: list[MonthRow] = [MonthRow(month=m) for m in range(N)]

    # Distribute revenue into absorption windows (guard: only months < N)
    for p in priced_phases:
        s = p["closeMonth"]
        dur = p["absorbMonths"]
        units = p["units"]
        price = p["price"] * (1 + sens.priceAdj)
        upm = units // dur
        remainder = units % dur

        for offset in range(dur):
            m = s + offset
            if m >= N:
                break
            u = upm if offset < dur - 1 else upm + remainder
            rev = u * price
            monthly[m].revenue += rev
            monthly[m].costs += rev * comm   # commission in same month as revenue

    # Distribute cost items (guard: only months < N)
    for c in deal.costs:
        adj = 1 + sens.costAdj
        for offset in range(c.duration):
            m = c.startMonth + offset
            if m >= N:
                break
            monthly[m].costs += (c.amount * adj) / c.duration

    # Per-unit construction costs: spread over build window [prevClose, closeMonth)
    # This allows the optimizer to see cost impact when redistributing units across phases.
    prev_close = 0
    for p in priced_phases:
        if p.get("hardCostPerUnit") is None:
            prev_close = p["closeMonth"]
            continue
        phase_cost = p["units"] * p["hardCostPerUnit"] * (1 + sens.costAdj)
        build_start = prev_close
        build_end   = p["closeMonth"]   # exclusive
        build_dur   = max(1, build_end - build_start)
        monthly_cost = phase_cost / build_dur
        for m in range(build_start, build_end):
            if m >= N:
                break
            monthly[m].costs += monthly_cost
        prev_close = p["closeMonth"]

    return finish_model(deal, monthly, total_revenue, total_dev_costs, total_units)
