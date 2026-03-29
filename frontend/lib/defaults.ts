import type { Deal, BTSPhase, LDPhase, CostItem, Partner, Financing, WaterfallConfig, Sensitivity, UnitGrouping } from "./types";

function basePartners(): Partner[] {
  return [
    { id: "inv1", name: "Investor", role: "lp", equityShare: 0.60, capitalContribution: 0 },
    { id: "gp1",  name: "First Quarter, LLC", role: "gp", equityShare: 0.40, capitalContribution: 0 },
  ];
}

function baseFinancing(): Financing {
  return { type: "private", ltc: 1.0, rate: 0.085, origPts: 0.005, term: 36 };
}

function baseWaterfall(): WaterfallConfig {
  return { enabled: false, prefRate: 0.08, promoteAbovePref: 0.70, tiers: [] };
}

function baseSensitivity(): Sensitivity {
  return { costAdj: 0, priceAdj: 0, delayMonths: 0 };
}

function baseGrouping(): UnitGrouping {
  return { groupSize: 1, minGroups: 1 };
}

const BTS_COSTS: CostItem[] = [
  { id: "land",      name: "Land Acquisition",         amount: 2500000,  startMonth: 0,  duration: 1,  category: "land" },
  { id: "timber",    name: "Timber Sales",             amount: -20000,   startMonth: 1,  duration: 1,  category: "land" },
  { id: "parcel",    name: "Surplus Parcel Sale",      amount: -2000000, startMonth: 34, duration: 1,  category: "land" },
  { id: "esa",       name: "Phase I ESA",              amount: 30000,    startMonth: 0,  duration: 1,  category: "soft" },
  { id: "wetland",   name: "Wetland/Stream Mitigation",amount: 76000,    startMonth: 0,  duration: 1,  category: "soft" },
  { id: "ins",       name: "General Liability Ins.",   amount: 60000,    startMonth: 0,  duration: 37, category: "soft" },
  { id: "grading",   name: "Grading (Turnkey)",        amount: 2380000,  startMonth: 1,  duration: 5,  category: "hard" },
  { id: "c13",       name: "Construction (Phase 1-3)", amount: 9072000,  startMonth: 6,  duration: 18, category: "hard" },
  { id: "c45",       name: "Construction (Phase 4-5)", amount: 8064000,  startMonth: 24, duration: 12, category: "hard" },
  { id: "landscape", name: "Landscaping",              amount: 25000,    startMonth: 9,  duration: 1,  category: "hard" },
  { id: "lights",    name: "Street Lights",            amount: 60000,    startMonth: 10, duration: 1,  category: "hard" },
  { id: "legal",     name: "Legal Services",           amount: 10000,    startMonth: 0,  duration: 1,  category: "soft" },
  { id: "devfee",    name: "Development Fee",          amount: 300000,   startMonth: 0,  duration: 1,  category: "fee"  },
  { id: "mgmt",      name: "Management Fee",           amount: 300000,   startMonth: 6,  duration: 30, category: "fee"  },
  { id: "mkt",       name: "Marketing",                amount: 120000,   startMonth: 0,  duration: 36, category: "soft" },
  { id: "adem1",     name: "ADEM (Initial)",           amount: 4250,     startMonth: 0,  duration: 1,  category: "soft" },
  { id: "adem2",     name: "ADEM (Monitoring)",        amount: 15750,    startMonth: 1,  duration: 35, category: "soft" },
  { id: "cont",      name: "Contingency",              amount: 300000,   startMonth: 6,  duration: 30, category: "soft" },
];

export function createDefaultDeal(type: Deal["dealType"]): Deal {
  const base = {
    id: "",
    name: "",
    location: "",
    dealType: type,
    duration: 37,
    financing: baseFinancing(),
    partners: basePartners(),
    waterfall: baseWaterfall(),
    costs: [] as CostItem[],
    sensitivity: baseSensitivity(),
    commissionRate: 0.06,
  };

  if (type === "buildToSell") {
    return {
      ...base,
      duration: 37,
      escalation: 0.025,
      unitGrouping: baseGrouping(),
      phases: [
        { id: "p1", name: "Phase 1", units: 12, basePrice: 475000, closeMonth: 11, absorbMonths: 2 },
        { id: "p2", name: "Phase 2", units: 12, basePrice: 475000, closeMonth: 17, absorbMonths: 2 },
        { id: "p3", name: "Phase 3", units: 12, basePrice: 475000, closeMonth: 23, absorbMonths: 2 },
        { id: "p4", name: "Phase 4", units: 16, basePrice: 475000, closeMonth: 29, absorbMonths: 2 },
        { id: "p5", name: "Phase 5", units: 16, basePrice: 475000, closeMonth: 35, absorbMonths: 2 },
      ],
      costs: BTS_COSTS.map(c => ({ ...c })),
    };
  }

  if (type === "buildToRent") {
    return {
      ...base,
      duration: 60,
      units: 68,
      avgRent: 1800,
      vacancyRate: 0.05,
      opexRatio: 0.40,
      exitCapRate: 0.065,
      holdYears: 5,
      rentGrowth: 0.03,
      constructionMonths: 18,
      stabilizationMonths: 3,
      costs: [
        { id: "land",    name: "Land Acquisition", amount: 2500000,  startMonth: 0,  duration: 1,  category: "land" },
        { id: "constr",  name: "Construction",     amount: 17000000, startMonth: 3,  duration: 18, category: "hard" },
        { id: "soft",    name: "Soft Costs",       amount: 2000000,  startMonth: 0,  duration: 20, category: "soft" },
        { id: "cont",    name: "Contingency",      amount: 500000,   startMonth: 3,  duration: 18, category: "soft" },
      ],
    };
  }

  if (type === "valueAdd") {
    return {
      ...base,
      duration: 36,
      acquisitionPrice: 4000000,
      currentNOI: 500000,
      renoMonths: 12,
      stabilizedNOI: 800000,
      exitCapRate: 0.07,
      holdYears: 3,
      costs: [
        { id: "acq",   name: "Acquisition",  amount: 4000000, startMonth: 0,  duration: 1,  category: "land" },
        { id: "reno",  name: "Renovation",   amount: 1500000, startMonth: 1,  duration: 12, category: "hard" },
        { id: "soft",  name: "Soft Costs",   amount: 300000,  startMonth: 0,  duration: 12, category: "soft" },
        { id: "cont",  name: "Contingency",  amount: 200000,  startMonth: 1,  duration: 12, category: "soft" },
      ],
    };
  }

  // landDev
  return {
    ...base,
    duration: 24,
    lotPrice: 85000,
    lotEscalation: 0.02,
    lotGrouping: baseGrouping(),
    ldPhases: [
      { id: "p1", name: "Phase 1", lots: 25, closeMonth: 8,  absorbMonths: 3 },
      { id: "p2", name: "Phase 2", lots: 25, closeMonth: 14, absorbMonths: 3 },
      { id: "p3", name: "Phase 3", lots: 25, closeMonth: 18, absorbMonths: 3 },
      { id: "p4", name: "Phase 4", lots: 25, closeMonth: 22, absorbMonths: 3 },
    ],
    costs: [
      { id: "land",   name: "Raw Land",                amount: 1500000, startMonth: 0, duration: 1,  category: "land" },
      { id: "civil",  name: "Civil Engineering",       amount: 200000,  startMonth: 0, duration: 3,  category: "soft" },
      { id: "grade",  name: "Grading & Roads",         amount: 2000000, startMonth: 1, duration: 6,  category: "hard" },
      { id: "util",   name: "Utilities",               amount: 1500000, startMonth: 2, duration: 8,  category: "hard" },
      { id: "entitle",name: "Entitlements & Permits",  amount: 300000,  startMonth: 0, duration: 4,  category: "soft" },
      { id: "cont",   name: "Contingency",             amount: 300000,  startMonth: 1, duration: 10, category: "soft" },
    ],
  };
}
