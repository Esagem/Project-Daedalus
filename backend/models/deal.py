from __future__ import annotations
from typing import Literal, Optional, Any
from pydantic import BaseModel, Field


class Financing(BaseModel):
    type: Literal["bank", "private", "mixed", "cash"] = "private"
    ltc: float = 1.0
    rate: float = 0.085
    origPts: float = 0.005
    term: int = 36


class Partner(BaseModel):
    id: str
    name: str
    role: Literal["gp", "lp"]
    equityShare: float
    capitalContribution: float = 0.0


class WaterfallTier(BaseModel):
    """
    type options:
      'oc'      – return of capital to LPs
      'pref'    – preferred return at `rate` on peak capital
      'catchup' – GP catch-up to `gpTarget` share of total distributions
      'split'   – residual split at lpSplit / gpSplit
    """
    type: Literal["oc", "pref", "catchup", "split"]
    name: str = ""
    rate: Optional[float] = None       # used by 'pref'
    gpTarget: Optional[float] = None   # used by 'catchup'
    lpSplit: Optional[float] = None    # used by 'split'
    gpSplit: Optional[float] = None    # used by 'split'


class WaterfallConfig(BaseModel):
    enabled: bool = False
    prefRate: float = 0.08
    promoteAbovePref: float = 0.70
    tiers: list[WaterfallTier] = Field(default_factory=list)


class CostItem(BaseModel):
    id: str
    name: str
    amount: float
    startMonth: int
    duration: int
    category: Literal["land", "hard", "soft", "fee", "financing"]
    notes: Optional[str] = None
    phaseId: Optional[str] = None


class Sensitivity(BaseModel):
    costAdj: float = 0.0
    priceAdj: float = 0.0
    delayMonths: int = 0


class BTSPhase(BaseModel):
    id: str
    name: str
    units: int
    basePrice: float
    closeMonth: int
    absorbMonths: int
    hardCostPerUnit: Optional[float] = None   # construction cost per unit; if set, phase cost = units × this, spread over build window


class LDPhase(BaseModel):
    id: str
    name: str
    lots: int
    closeMonth: int
    absorbMonths: int
    infraCostPerLot: Optional[float] = None   # infrastructure cost per lot; if set, phase cost = lots × this, spread over build window


class UnitGrouping(BaseModel):
    """Structural connection constraint for units/lots per phase.
    groupSize = number of units that must be built together (e.g. 4 for a
    4-unit townhome building). Optimizer will snap any unit count change to
    the nearest multiple of groupSize.
    """
    groupSize: int = 1          # 1 = no constraint (detached units, lots, etc.)
    minGroups: int = 1          # minimum number of groups per phase


class Deal(BaseModel):
    id: str
    name: str
    location: str = ""
    dealType: Literal["buildToSell", "buildToRent", "valueAdd", "landDev"]
    duration: int

    financing: Financing = Field(default_factory=Financing)
    partners: list[Partner] = Field(default_factory=list)
    waterfall: WaterfallConfig = Field(default_factory=WaterfallConfig)
    costs: list[CostItem] = Field(default_factory=list)
    sensitivity: Sensitivity = Field(default_factory=Sensitivity)

    # buildToSell
    escalation: Optional[float] = None
    commissionRate: float = 0.06
    phases: Optional[list[BTSPhase]] = None
    unitGrouping: UnitGrouping = Field(default_factory=UnitGrouping)

    # buildToRent
    units: Optional[int] = None
    avgRent: Optional[float] = None
    vacancyRate: Optional[float] = None
    opexRatio: Optional[float] = None
    exitCapRate: Optional[float] = None
    holdYears: Optional[int] = None
    rentGrowth: Optional[float] = None
    constructionMonths: Optional[int] = None
    stabilizationMonths: Optional[int] = None

    # valueAdd
    acquisitionPrice: Optional[float] = None
    currentNOI: Optional[float] = None
    renoMonths: Optional[int] = None
    stabilizedNOI: Optional[float] = None
    holdYearsVA: Optional[int] = None  # hold period after stabilization

    # landDev
    ldPhases: Optional[list[LDPhase]] = None
    lotPrice: Optional[float] = None
    lotEscalation: Optional[float] = None
    lotGrouping: UnitGrouping = Field(default_factory=UnitGrouping)
