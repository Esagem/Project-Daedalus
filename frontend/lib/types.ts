export type DealType = "buildToSell" | "buildToRent" | "valueAdd" | "landDev";
export type PartnerRole = "gp" | "lp";
export type CostCategory = "land" | "hard" | "soft" | "fee" | "financing";
export type FinancingType = "bank" | "private" | "mixed" | "cash";
export type WaterfallTierType = "oc" | "pref" | "catchup" | "split";

export interface Financing {
  type: FinancingType;
  ltc: number;
  rate: number;
  origPts: number;
  term: number;
}

export interface Partner {
  id: string;
  name: string;
  role: PartnerRole;
  equityShare: number;
  capitalContribution: number;
}

export interface WaterfallTier {
  type: WaterfallTierType;
  name: string;
  rate?: number;       // 'pref'
  gpTarget?: number;   // 'catchup'
  lpSplit?: number;    // 'split'
  gpSplit?: number;    // 'split'
}

export interface WaterfallConfig {
  enabled: boolean;
  prefRate: number;
  promoteAbovePref: number;
  tiers: WaterfallTier[];
}

export interface CostItem {
  id: string;
  name: string;
  amount: number;
  startMonth: number;
  duration: number;
  category: CostCategory;
  notes?: string;
  phaseId?: string;
}

export interface Sensitivity {
  costAdj: number;
  priceAdj: number;
  delayMonths: number;
}

export interface UnitGrouping {
  groupSize: number;   // units that must be built together (e.g. 4 for a 4-unit townhome block)
  minGroups: number;   // minimum groups per phase
}

export interface BTSPhase {
  id: string;
  name: string;
  units: number;
  basePrice: number;
  closeMonth: number;
  absorbMonths: number;
  hardCostPerUnit?: number;   // if set, construction cost = units × this; enables phaseBalance optimizer
}

export interface LDPhase {
  id: string;
  name: string;
  lots: number;
  closeMonth: number;
  absorbMonths: number;
  infraCostPerLot?: number;   // if set, infra cost = lots × this; enables phaseBalance optimizer
}

export interface Deal {
  id: string;
  name: string;
  location: string;
  dealType: DealType;
  duration: number;
  financing: Financing;
  partners: Partner[];
  waterfall: WaterfallConfig;
  costs: CostItem[];
  sensitivity: Sensitivity;
  // BTS
  escalation?: number;
  commissionRate?: number;
  phases?: BTSPhase[];
  unitGrouping: UnitGrouping;
  // BTR
  units?: number;
  avgRent?: number;
  vacancyRate?: number;
  opexRatio?: number;
  exitCapRate?: number;
  holdYears?: number;
  rentGrowth?: number;
  constructionMonths?: number;
  stabilizationMonths?: number;
  // VA
  acquisitionPrice?: number;
  currentNOI?: number;
  renoMonths?: number;
  stabilizedNOI?: number;
  holdYearsVA?: number;
  // LD
  ldPhases?: LDPhase[];
  lotPrice?: number;
  lotEscalation?: number;
  lotGrouping: UnitGrouping;
}

// ── Model output ─────────────────────────────────────────────────────────────

export interface CashFlowRow {
  month: number;
  revenue: number;
  costs: number;
  ncf: number;
  begBal: number;
  draw: number;
  interest: number;
  repay: number;
  endBal: number;
  cumCosts: number;
  cumRev: number;
  deployed: number;
  label: string;
}

export interface PartnerReturn extends Partner {
  equity: number;
  interest: number;
  orig: number;
  fees: number;
  total: number;
  capitalAtRisk: number;
  roi?: number;
  annualized?: number;
}

export interface DealModel {
  totalRevenue: number;
  totalDevCosts: number;
  totalInterest: number;
  origFee: number;
  netProfit: number;
  peakCapital: number;
  capEfficiency: number;
  margin: number;
  irr?: number;
  profitPerUnit: number;
  totalUnits: number;
  cashFlow: CashFlowRow[];
  partnerReturns: PartnerReturn[];
  // BTR / VA extras
  exitValue?: number;
  stabilizedNOI?: number;
  holdCashFlow?: number;
}

export interface ScenarioResult extends DealModel {
  name: string;
  costAdj: number;
  priceAdj: number;
}

export interface DealListItem {
  id: string;
  name: string;
  deal_type: DealType;
  location: string;
  updated_at: string;
}

// ── Portfolio / Snapshots ─────────────────────────────────────────────────────

export interface PortfolioDeal extends DealListItem {
  model: DealModel | null;
}

export interface SnapshotItem {
  id: string;
  deal_id: string;
  name: string;
  created_at: string;
}

// ── Optimizer ─────────────────────────────────────────────────────────────────

export type OptimizeObjective =
  | "maxProfit"
  | "maxLPROI"
  | "maxIRR"
  | "maxCapEfficiency"
  | "minPeakCapital";

export type OptimizeVariable = "lpEquity" | "origPts" | "phaseShift" | "absorbSpeed" | "phaseBalance";

export interface OptimizeConstraints {
  minMargin?:      number;
  maxPeakCapital?: number;
  minLPROI?:       number;
}

export interface OptimizeRequest {
  deal:        Deal;
  objective:   OptimizeObjective;
  variables:   OptimizeVariable[];
  constraints: OptimizeConstraints;
}

export interface MetricDelta {
  original:  number | null;
  optimized: number | null;
  change:    number | null;
}

export interface OptimizeResult {
  success:       boolean;
  message:       string;
  original:      DealModel;
  optimized:     DealModel;
  changes:       Record<string, { from: number; to: number }>;
  delta:         Record<string, MetricDelta>;
  optimizedDeal: Deal;
}
