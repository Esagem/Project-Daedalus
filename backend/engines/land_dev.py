"""
Land Development financial engine.
"""
from __future__ import annotations
from .common import MonthRow, finish_model
from models.deal import Deal


def run_land_dev(deal: Deal) -> dict:
    sens = deal.sensitivity
    lot_price = deal.lotPrice or 85000.0
    lot_esc = deal.lotEscalation or 0.0
    ld_phases = deal.ldPhases or []

    priced_phases = []
    for i, p in enumerate(ld_phases):
        price = lot_price * ((1 + lot_esc) ** i)
        revenue = p.lots * price * (1 + sens.priceAdj)
        priced_phases.append({**p.model_dump(), "price": price, "revenue": revenue})

    total_lots = sum(p["lots"] for p in priced_phases)
    total_revenue = sum(p["revenue"] for p in priced_phases)
    per_lot_costs = sum(
        p["lots"] * p["infraCostPerLot"]
        for p in priced_phases
        if p.get("infraCostPerLot") is not None
    )
    total_costs = (
        sum(c.amount for c in deal.costs) * (1 + sens.costAdj)
        + per_lot_costs * (1 + sens.costAdj)
    )

    N = deal.duration
    monthly: list[MonthRow] = [MonthRow(month=m) for m in range(N)]

    for p in priced_phases:
        s = p["closeMonth"]
        dur = p["absorbMonths"]
        lots = p["lots"]
        price = p["price"] * (1 + sens.priceAdj)
        lpm = lots // dur
        remainder = lots % dur

        for offset in range(dur):
            m = s + offset
            if m >= N:
                break
            l = lpm if offset < dur - 1 else lpm + remainder
            monthly[m].revenue += l * price

    for c in deal.costs:
        adj = 1 + sens.costAdj
        for offset in range(c.duration):
            m = c.startMonth + offset
            if m >= N:
                break
            monthly[m].costs += (c.amount * adj) / c.duration

    # Per-lot infrastructure costs: spread over build window [prevClose, closeMonth)
    prev_close = 0
    for p in priced_phases:
        if p.get("infraCostPerLot") is None:
            prev_close = p["closeMonth"]
            continue
        phase_cost   = p["lots"] * p["infraCostPerLot"] * (1 + sens.costAdj)
        build_start  = prev_close
        build_end    = p["closeMonth"]
        build_dur    = max(1, build_end - build_start)
        monthly_cost = phase_cost / build_dur
        for m in range(build_start, build_end):
            if m >= N:
                break
            monthly[m].costs += monthly_cost
        prev_close = p["closeMonth"]

    return finish_model(deal, monthly, total_revenue, total_costs, total_lots)
