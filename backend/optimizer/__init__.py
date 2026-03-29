"""
Deal Optimizer — Mons Civitas Deal Analyzer

Optimizes variables a developer actually controls that are independent of
the construction plan:

  - lpEquity:      LP equity share (negotiated with equity partners)
  - origPts:       Origination points (negotiated with lender)
  - phaseShift:    Delay all phase close months 0–12 months (permits, market)
  - absorbSpeed:   Absorption rate — how fast units are sold/closed
  - phaseBalance:  Redistribute units/lots across phases while holding the
                   total fixed. Costs scale correctly via hardCostPerUnit /
                   infraCostPerLot on each phase — so front-loading units
                   increases upfront costs just as it does on a real project.
                   Snaps to unitGrouping.groupSize; floor = minGroups per phase.

Not included:
  - priceMult:    Market sets sale prices
  - ltc:          Lender sets LTC
"""
from __future__ import annotations
from typing import Literal, Optional
from pydantic import BaseModel, Field
import numpy as np
from scipy.optimize import differential_evolution

from models.deal import Deal
from engines import run_model


# ── Models ────────────────────────────────────────────────────────────────────

ObjectiveId = Literal["maxProfit", "maxLPROI", "maxIRR", "maxCapEfficiency", "minPeakCapital"]
VariableId  = Literal["lpEquity", "origPts", "phaseShift", "absorbSpeed", "phaseBalance"]


class OptimizeConstraints(BaseModel):
    minMargin:      Optional[float] = None
    maxPeakCapital: Optional[float] = None
    minLPROI:       Optional[float] = None


class OptimizeRequest(BaseModel):
    deal:        Deal
    objective:   ObjectiveId         = "maxProfit"
    variables:   list[VariableId]    = Field(default_factory=lambda: ["lpEquity", "phaseShift"])
    constraints: OptimizeConstraints = Field(default_factory=OptimizeConstraints)


class OptimizeResult(BaseModel):
    success:       bool
    message:       str
    original:      dict
    optimized:     dict
    changes:       dict[str, dict]
    delta:         dict[str, dict]
    optimizedDeal: dict


# ── Bounds & labels ───────────────────────────────────────────────────────────

BOUNDS: dict[str, tuple[float, float]] = {
    "lpEquity":   (0.20, 0.90),
    "origPts":    (0.000, 0.030),
    "phaseShift": (0.0, 12.0),
    "absorbSpeed":(0.50, 2.00),
    # phaseBalance bounds are built dynamically per deal
}

LABELS: dict[str, str] = {
    "lpEquity":    "LP Equity Share",
    "origPts":     "Origination Points",
    "phaseShift":  "Phase Delay",
    "absorbSpeed": "Absorption Speed",
    "phaseBalance":"Phase Unit Distribution",
}


# ── phaseBalance helpers ──────────────────────────────────────────────────────

def _phase_balance_info(deal: Deal) -> dict | None:
    """
    Return grouping/count info needed to build phaseBalance dimensions.
    Returns None if phaseBalance is not applicable (< 2 phases, or no
    hardCostPerUnit / infraCostPerLot set on any phase — without per-unit
    costs the optimizer has no real cost signal).
    """
    is_bts = bool(deal.phases)
    phases = deal.phases if is_bts else (deal.ldPhases or [])
    if len(phases) < 2:
        return None

    if is_bts:
        has_cost = any(p.hardCostPerUnit is not None for p in phases)
        counts   = [p.units for p in phases]
        grouping = deal.unitGrouping
    else:
        has_cost = any(p.infraCostPerLot is not None for p in phases)
        counts   = [p.lots for p in phases]
        grouping = deal.lotGrouping

    if not has_cost:
        return None   # no per-unit cost → optimizer has no cost signal, skip

    g     = grouping.groupSize
    min_g = grouping.minGroups
    total_groups = max(len(phases) * min_g, round(sum(counts) / g))

    return {
        "is_bts":        is_bts,
        "phases":        phases,
        "counts":        counts,
        "total_groups":  total_groups,
        "g":             g,
        "min_g":         min_g,
        "N":             len(phases),
    }


def _snap_groups(raw: list[float], total_groups: int, min_g: int) -> list[int]:
    """
    Snap N-1 raw group values to integers, clamp each to [min_g, ...],
    assign remainder to the last phase (also clamped to min_g).
    Total groups is preserved.
    """
    N       = len(raw) + 1
    snapped = []
    allocated = 0
    for i, v in enumerate(raw):
        remaining_phases = N - 1 - i   # phases after this one (excluding last)
        # Max we can take here: leave at least min_g for every remaining phase
        cap = total_groups - allocated - remaining_phases * min_g - min_g
        val = max(min_g, min(round(v), cap))
        snapped.append(val)
        allocated += val
    last = max(min_g, total_groups - allocated)
    return snapped + [last]


def _build_balance_bounds(pi: dict) -> list[tuple[float, float]]:
    """N-1 bounds for phaseBalance dimensions."""
    total_groups = pi["total_groups"]
    min_g        = pi["min_g"]
    N            = pi["N"]
    bounds = []
    for i in range(N - 1):
        remaining = N - 1 - i   # phases after this one
        ub = float(total_groups - remaining * min_g - min_g)
        bounds.append((float(min_g), max(float(min_g), ub)))
    return bounds


def _x0_balance(pi: dict) -> list[float]:
    """Current group counts for phases 0..N-2 as starting point."""
    g     = pi["g"]
    min_g = pi["min_g"]
    return [float(max(min_g, round(c / g))) for c in pi["counts"][:-1]]


# ── Flat parameter builder ────────────────────────────────────────────────────

def _build_params(deal: Deal, variables: list[VariableId], pi: dict | None):
    """
    Returns (bounds, x0, slices) where slices maps variableId -> slice in
    the flat vector. phaseBalance expands to N-1 dimensions.
    """
    bounds: list[tuple[float, float]] = []
    x0:    list[float]                = []
    slices: dict[str, slice]          = {}
    lp_eq = sum(p.equityShare for p in deal.partners if p.role == "lp")

    for var in variables:
        start = len(bounds)
        if var == "lpEquity":
            bounds.append(BOUNDS["lpEquity"]); x0.append(lp_eq)
        elif var == "origPts":
            bounds.append(BOUNDS["origPts"]); x0.append(deal.financing.origPts)
        elif var == "phaseShift":
            bounds.append(BOUNDS["phaseShift"]); x0.append(0.0)
        elif var == "absorbSpeed":
            bounds.append(BOUNDS["absorbSpeed"]); x0.append(1.0)
        elif var == "phaseBalance" and pi is not None:
            for b in _build_balance_bounds(pi):
                bounds.append(b)
            for v in _x0_balance(pi):
                x0.append(v)
        slices[var] = slice(start, len(bounds))

    return bounds, x0, slices


# ── Apply flat x ──────────────────────────────────────────────────────────────

def _apply(deal: Deal, variables: list[VariableId],
           x: np.ndarray, slices: dict[str, slice], pi: dict | None) -> Deal:
    d = deal.model_copy(deep=True)

    for var in variables:
        val = x[slices[var]]

        if var == "lpEquity":
            tgt = float(val[0])
            lps = [p for p in d.partners if p.role == "lp"]
            gps = [p for p in d.partners if p.role == "gp"]
            cur_lp = sum(p.equityShare for p in lps)
            cur_gp = sum(p.equityShare for p in gps)
            if lps and cur_lp > 0:
                for p in lps:   p.equityShare = p.equityShare / cur_lp * tgt
            if gps and cur_gp > 0:
                for p in gps:   p.equityShare = p.equityShare / cur_gp * (1.0 - tgt)

        elif var == "origPts":
            d.financing.origPts = float(val[0])

        elif var == "phaseShift":
            shift = round(float(val[0]))
            for phases in (d.phases, d.ldPhases):
                if phases:
                    for ph in phases:
                        ph.closeMonth = max(1, min(d.duration, ph.closeMonth + shift))

        elif var == "absorbSpeed":
            spd = float(val[0])
            for phases in (d.phases, d.ldPhases):
                if phases:
                    for ph in phases:
                        ph.absorbMonths = max(1, round(ph.absorbMonths / spd))

        elif var == "phaseBalance" and pi is not None:
            g            = pi["g"]
            min_g        = pi["min_g"]
            total_groups = pi["total_groups"]
            group_counts = _snap_groups(list(val), total_groups, min_g)
            if d.phases:
                for ph, gc in zip(d.phases, group_counts):
                    ph.units = gc * g
            elif d.ldPhases:
                for ph, gc in zip(d.ldPhases, group_counts):
                    ph.lots = gc * g

    return d


# ── Objective + penalty ───────────────────────────────────────────────────────

def _obj_val(model: dict, objective: ObjectiveId) -> float:
    lp = next((p for p in model.get("partnerReturns", []) if p["role"] == "lp"), None)
    match objective:
        case "maxProfit":        return -model["netProfit"]
        case "maxLPROI":         return -(lp["roi"] if lp and lp.get("roi") is not None else 0.0)
        case "maxIRR":           return -(model.get("irr") or 0.0)
        case "maxCapEfficiency": return -(model.get("capEfficiency") or 0.0)
        case "minPeakCapital":   return  model["peakCapital"]
        case _:                  return 0.0


def _penalty(model: dict, cons: OptimizeConstraints) -> float:
    penalty = 0.0
    lp = next((p for p in model.get("partnerReturns", []) if p["role"] == "lp"), None)
    if cons.minMargin is not None:
        viol = cons.minMargin - model["margin"]
        if viol > 0: penalty += viol * 5e6
    if cons.maxPeakCapital is not None:
        viol = model["peakCapital"] - cons.maxPeakCapital
        if viol > 0: penalty += viol * 50
    if cons.minLPROI is not None and lp:
        viol = cons.minLPROI - (lp.get("roi") or 0.0)
        if viol > 0: penalty += viol * 5e6
    return penalty


# ── Main ──────────────────────────────────────────────────────────────────────

def run_optimize(req: OptimizeRequest) -> OptimizeResult:
    deal      = req.deal
    variables = list(req.variables)
    objective = req.objective
    cons      = req.constraints

    has_phases = bool(deal.phases or deal.ldPhases)
    if not has_phases:
        variables = [v for v in variables if v not in ("phaseShift", "absorbSpeed", "phaseBalance")]

    pi = _phase_balance_info(deal)
    if pi is None and "phaseBalance" in variables:
        variables = [v for v in variables if v != "phaseBalance"]

    if not variables:
        m = run_model(deal)
        return OptimizeResult(
            success=False,
            message="No applicable variables. For Phase Unit Distribution, set Hard Cost Per Unit on each phase.",
            original=m, optimized=m, changes={}, delta={},
            optimizedDeal=deal.model_dump(),
        )

    original_model             = run_model(deal)
    bounds, x0_list, slices    = _build_params(deal, variables, pi)

    def objective_fn(x: np.ndarray) -> float:
        try:
            d = _apply(deal, variables, x, slices, pi)
            m = run_model(d)
            return _obj_val(m, objective) + _penalty(m, cons)
        except Exception:
            return 1e12

    result = differential_evolution(
        objective_fn, bounds,
        seed=42, maxiter=300, popsize=12, tol=1e-5,
        mutation=(0.5, 1.5), recombination=0.7,
        workers=1, init="latinhypercube",
    )

    if result.fun > 1e11:
        return OptimizeResult(
            success=False,
            message="Could not find a feasible solution. Try relaxing your constraints.",
            original=original_model, optimized=original_model,
            changes={}, delta={},
            optimizedDeal=deal.model_dump(),
        )

    opt_deal  = _apply(deal, variables, result.x, slices, pi)
    opt_model = run_model(opt_deal)

    # ── Changes ───────────────────────────────────────────────────────────────
    changes: dict[str, dict] = {}
    for var in variables:
        sl  = slices[var]
        x0v = x0_list[sl] if isinstance(x0_list, list) else np.array(x0_list)[sl]
        xfv = result.x[sl]

        if var == "phaseShift":
            changes[var] = {"label": LABELS[var], "from": 0, "to": round(float(xfv[0])), "unit": "months"}
        elif var == "absorbSpeed":
            changes[var] = {"label": LABELS[var], "from": round(float(x0v[0]), 2), "to": round(float(xfv[0]), 2), "unit": "×"}
        elif var == "phaseBalance" and pi is not None:
            g            = pi["g"]
            min_g        = pi["min_g"]
            total_groups = pi["total_groups"]
            orig_groups  = _snap_groups(list(np.array(x0_list)[sl]), total_groups, min_g)
            opt_groups   = _snap_groups(list(xfv), total_groups, min_g)
            phase_list   = pi["phases"]
            phases_detail = [
                {"name": ph.name, "from": og * g, "to": ng * g}
                for ph, og, ng in zip(phase_list, orig_groups, opt_groups)
            ]
            changes[var] = {
                "label":  LABELS[var],
                "from":   sum(og * g for og in orig_groups),
                "to":     sum(ng * g for ng in opt_groups),
                "unit":   "units total",
                "phases": phases_detail,
            }
        else:
            changes[var] = {"label": LABELS[var], "from": round(float(x0v[0]), 4), "to": round(float(xfv[0]), 4), "unit": "%"}

    # ── Delta ─────────────────────────────────────────────────────────────────
    orig_lp = next((p for p in original_model.get("partnerReturns", []) if p["role"] == "lp"), None)
    opt_lp  = next((p for p in opt_model.get("partnerReturns",  []) if p["role"] == "lp"), None)

    def _d(o, n):
        return {"original": o, "optimized": n,
                "change": ((n or 0) - (o or 0)) if (o is not None or n is not None) else None}

    delta = {
        "netProfit":     _d(original_model["netProfit"],         opt_model["netProfit"]),
        "margin":        _d(original_model["margin"],            opt_model["margin"]),
        "peakCapital":   _d(original_model["peakCapital"],       opt_model["peakCapital"]),
        "capEfficiency": _d(original_model.get("capEfficiency"), opt_model.get("capEfficiency")),
        "irr":           _d(original_model.get("irr"),           opt_model.get("irr")),
        "lpROI":         _d(orig_lp.get("roi")        if orig_lp else None, opt_lp.get("roi")        if opt_lp else None),
        "lpAnnualized":  _d(orig_lp.get("annualized") if orig_lp else None, opt_lp.get("annualized") if opt_lp else None),
    }

    return OptimizeResult(
        success=True,
        message=f"Optimized in {result.nfev} evaluations. Variables: {', '.join(LABELS[v] for v in variables if v in LABELS)}.",
        original=original_model,
        optimized=opt_model,
        changes=changes,
        delta=delta,
        optimizedDeal=opt_deal.model_dump(),
    )
