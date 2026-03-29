"use client";

import { Card, Inp } from "@/components/ui";
import type { Deal, DealModel, WaterfallTier } from "@/lib/types";

type Updater = (fn: (d: Deal) => Deal) => void;

function setPath(obj: Record<string, unknown>, path: string, val: unknown): Record<string, unknown> {
  const keys = path.split(".");
  const root = { ...obj };
  let cur: Record<string, unknown> = root;
  for (let i = 0; i < keys.length - 1; i++) {
    const k = keys[i];
    const next = Array.isArray(cur[k])
      ? [...(cur[k] as unknown[])]
      : { ...(cur[k] as object) };
    cur[k] = next;
    cur = next as Record<string, unknown>;
  }
  cur[keys[keys.length - 1]] = val;
  return root;
}

// ── Section wrapper with collapse ────────────────────────────────────────────
function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="border border-stone-800 rounded-xl overflow-hidden">
      <div className="px-4 py-2.5 bg-stone-900 border-b border-stone-800 text-xs font-semibold text-stone-500 tracking-widest uppercase">
        {title}
      </div>
      <div className="p-4 bg-stone-900 space-y-3">{children}</div>
    </div>
  );
}

// ── Row of two inputs ─────────────────────────────────────────────────────────
function Row({ children }: { children: React.ReactNode }) {
  return <div className="grid grid-cols-2 gap-3">{children}</div>;
}

const TIER_TYPE_LABELS: Record<string, string> = {
  oc:      "Return of Capital",
  pref:    "Preferred Return",
  catchup: "GP Catch-Up",
  split:   "Residual Split",
};

export function InputsTab({ deal, updateDeal, model }: {
  deal: Deal;
  updateDeal: Updater;
  model: DealModel | null;
}) {
  const u = (path: string, val: unknown) =>
    updateDeal((d) => setPath(d as unknown as Record<string, unknown>, path, val) as unknown as Deal);

  const isBTS = deal.dealType === "buildToSell";
  const isBTR = deal.dealType === "buildToRent";
  const isVA  = deal.dealType === "valueAdd";
  const isLD  = deal.dealType === "landDev";

  return (
    <div className="space-y-6">

      {/* ── Top grid ───────────────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">

        {/* Project */}
        <Section title="Project">
          <Inp label="Project Name" value={deal.name} onChange={(v) => u("name", v)} type="text" />
          <Inp label="Location" value={deal.location} onChange={(v) => u("location", v)} type="text" />
          <Inp label="Duration (months)" value={deal.duration} onChange={(v) => u("duration", v)} />

          {isBTS && (
            <>
              <Row>
                <Inp label="Price Escalation / Phase"
                  value={+((deal.escalation || 0) * 100).toFixed(2)}
                  onChange={(v) => u("escalation", (v as number) / 100)}
                  suffix="%" step={0.25} />
                <Inp label="Commission Rate"
                  value={+((deal.commissionRate || 0.06) * 100).toFixed(1)}
                  onChange={(v) => u("commissionRate", (v as number) / 100)}
                  suffix="%" step={0.5} />
              </Row>
            </>
          )}

          {isBTR && (
            <>
              <Row>
                <Inp label="Units" value={deal.units || 0} onChange={(v) => u("units", v)} />
                <Inp label="Avg Monthly Rent" value={deal.avgRent || 0} onChange={(v) => u("avgRent", v)} prefix="$" />
              </Row>
              <Row>
                <Inp label="Vacancy Rate" value={+((deal.vacancyRate || 0) * 100).toFixed(1)} onChange={(v) => u("vacancyRate", (v as number) / 100)} suffix="%" />
                <Inp label="OpEx Ratio" value={+((deal.opexRatio || 0) * 100).toFixed(1)} onChange={(v) => u("opexRatio", (v as number) / 100)} suffix="%" />
              </Row>
              <Row>
                <Inp label="Rent Growth / Yr" value={+((deal.rentGrowth || 0) * 100).toFixed(1)} onChange={(v) => u("rentGrowth", (v as number) / 100)} suffix="%" />
                <Inp label="Hold (years)" value={deal.holdYears || 5} onChange={(v) => u("holdYears", v)} />
              </Row>
              <Row>
                <Inp label="Exit Cap Rate" value={+((deal.exitCapRate || 0) * 100).toFixed(2)} onChange={(v) => u("exitCapRate", (v as number) / 100)} suffix="%" step={0.25} />
                <Inp label="Construction Mos" value={deal.constructionMonths || 18} onChange={(v) => u("constructionMonths", v)} />
              </Row>
              <Inp label="Stabilization Mos (ramp to full occupancy)"
                value={deal.stabilizationMonths || 3}
                onChange={(v) => u("stabilizationMonths", v)} />
            </>
          )}

          {isVA && (
            <>
              <Row>
                <Inp label="Current NOI" value={deal.currentNOI || 0} onChange={(v) => u("currentNOI", v)} prefix="$" />
                <Inp label="Stabilized NOI" value={deal.stabilizedNOI || 0} onChange={(v) => u("stabilizedNOI", v)} prefix="$" />
              </Row>
              <Row>
                <Inp label="Exit Cap Rate" value={+((deal.exitCapRate || 0) * 100).toFixed(2)} onChange={(v) => u("exitCapRate", (v as number) / 100)} suffix="%" step={0.25} />
                <Inp label="Reno Months" value={deal.renoMonths || 12} onChange={(v) => u("renoMonths", v)} />
              </Row>
              <Inp label="Hold (years after stabilization)" value={deal.holdYearsVA || 3} onChange={(v) => u("holdYearsVA", v)} />
            </>
          )}

          {isLD && (
            <Row>
              <Inp label="Lot Price" value={deal.lotPrice || 0} onChange={(v) => u("lotPrice", v)} prefix="$" />
              <Inp label="Lot Escalation" value={+((deal.lotEscalation || 0) * 100).toFixed(1)} onChange={(v) => u("lotEscalation", (v as number) / 100)} suffix="%" />
            </Row>
          )}
        </Section>

        {/* Financing */}
        <Section title="Financing">
          <Row>
            <Inp label="Loan-to-Cost" value={+((deal.financing.ltc) * 100).toFixed(0)} onChange={(v) => u("financing.ltc", (v as number) / 100)} suffix="%" step={5} />
            <Inp label="Interest Rate" value={+((deal.financing.rate) * 100).toFixed(2)} onChange={(v) => u("financing.rate", (v as number) / 100)} suffix="%" step={0.25} />
          </Row>
          <Row>
            <Inp label="Origination (pts)" value={+((deal.financing.origPts) * 100).toFixed(2)} onChange={(v) => u("financing.origPts", (v as number) / 100)} suffix="%" />
            <Inp label="Term (months)" value={deal.financing.term} onChange={(v) => u("financing.term", v)} />
          </Row>

          {/* Waterfall toggle */}
          <div className="pt-3 border-t border-stone-800">
            <label className="flex items-center gap-2 text-sm text-stone-400 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={deal.waterfall?.enabled || false}
                onChange={(e) => u("waterfall.enabled", e.target.checked)}
                className="accent-amber-600 w-4 h-4"
              />
              Enable GP/LP Waterfall
            </label>

            {deal.waterfall?.enabled && (
              <div className="mt-3 space-y-3">
                {/* Simple mode (no tiers) */}
                {(!deal.waterfall.tiers || deal.waterfall.tiers.length === 0) && (
                  <>
                    <Row>
                      <Inp label="Preferred Return" value={+((deal.waterfall.prefRate || 0) * 100).toFixed(1)} onChange={(v) => u("waterfall.prefRate", (v as number) / 100)} suffix="%" />
                      <Inp label="GP Promote" value={+((deal.waterfall.promoteAbovePref || 0) * 100).toFixed(0)} onChange={(v) => u("waterfall.promoteAbovePref", (v as number) / 100)} suffix="%" />
                    </Row>
                    <button
                      onClick={() => updateDeal((d) => ({
                        ...d,
                        waterfall: {
                          ...d.waterfall,
                          tiers: [
                            { type: "oc",      name: "Return of Capital" },
                            { type: "pref",    name: "Preferred Return", rate: d.waterfall.prefRate },
                            { type: "catchup", name: "GP Catch-Up", gpTarget: d.waterfall.promoteAbovePref },
                            { type: "split",   name: "Residual Split", lpSplit: 1 - d.waterfall.promoteAbovePref, gpSplit: d.waterfall.promoteAbovePref },
                          ],
                        },
                      }))}
                      className="text-xs text-stone-500 hover:text-amber-500 transition-colors"
                    >
                      → Switch to multi-tier waterfall
                    </button>
                  </>
                )}

                {/* Multi-tier mode */}
                {deal.waterfall.tiers && deal.waterfall.tiers.length > 0 && (
                  <div className="space-y-2">
                    {deal.waterfall.tiers.map((tier, i) => (
                      <div key={i} className="bg-stone-800/60 rounded-lg p-3">
                        <div className="flex items-center justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-stone-500 font-mono">{i + 1}</span>
                            <select
                              value={tier.type}
                              onChange={(e) => u(`waterfall.tiers.${i}.type`, e.target.value)}
                              className="bg-stone-700 border border-stone-600 rounded px-2 py-1 text-xs text-white"
                            >
                              {Object.entries(TIER_TYPE_LABELS).map(([v, label]) => (
                                <option key={v} value={v}>{label}</option>
                              ))}
                            </select>
                            <Inp
                              value={tier.name}
                              onChange={(v) => u(`waterfall.tiers.${i}.name`, v)}
                              type="text"
                              className="w-32"
                              placeholder="Label"
                            />
                          </div>
                          <button
                            onClick={() => updateDeal((d) => ({
                              ...d,
                              waterfall: { ...d.waterfall, tiers: d.waterfall.tiers.filter((_, j) => j !== i) },
                            }))}
                            className="text-red-500 hover:text-red-300 text-xs"
                          >×</button>
                        </div>
                        {tier.type === "pref" && (
                          <Inp label="Annual Pref Rate" value={+((tier.rate || 0) * 100).toFixed(1)} onChange={(v) => u(`waterfall.tiers.${i}.rate`, (v as number) / 100)} suffix="%" />
                        )}
                        {tier.type === "catchup" && (
                          <Inp label="GP Target %" value={+((tier.gpTarget || 0) * 100).toFixed(0)} onChange={(v) => u(`waterfall.tiers.${i}.gpTarget`, (v as number) / 100)} suffix="%" />
                        )}
                        {tier.type === "split" && (
                          <Row>
                            <Inp label="LP Split" value={+((tier.lpSplit || 0) * 100).toFixed(0)} onChange={(v) => u(`waterfall.tiers.${i}.lpSplit`, (v as number) / 100)} suffix="%" />
                            <Inp label="GP Split" value={+((tier.gpSplit || 0) * 100).toFixed(0)} onChange={(v) => u(`waterfall.tiers.${i}.gpSplit`, (v as number) / 100)} suffix="%" />
                          </Row>
                        )}
                      </div>
                    ))}
                    <button
                      onClick={() => updateDeal((d) => ({
                        ...d,
                        waterfall: {
                          ...d.waterfall,
                          tiers: [...d.waterfall.tiers, { type: "split", name: "Split", lpSplit: 0.5, gpSplit: 0.5 }],
                        },
                      }))}
                      className="w-full py-1.5 border border-dashed border-stone-700 rounded text-stone-500 text-xs hover:border-amber-600 hover:text-amber-500 transition-all"
                    >
                      + Add Tier
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
        </Section>

        {/* Partners */}
        <Section title="Partners">
          {deal.partners.map((p, i) => (
            <div key={p.id} className="bg-stone-800/50 rounded-lg p-3">
              <div className="flex items-center gap-2 mb-2">
                <Inp value={p.name} onChange={(v) => u(`partners.${i}.name`, v)} type="text" className="flex-1" />
                <select
                  value={p.role}
                  onChange={(e) => u(`partners.${i}.role`, e.target.value)}
                  className="bg-stone-700 border border-stone-600 rounded px-2 py-1.5 text-xs text-white"
                >
                  <option value="lp">LP</option>
                  <option value="gp">GP</option>
                </select>
                {deal.partners.length > 2 && (
                  <button
                    onClick={() => updateDeal((d) => ({ ...d, partners: d.partners.filter((_, j) => j !== i) }))}
                    className="text-red-500 text-xs hover:text-red-300"
                  >×</button>
                )}
              </div>
              <Inp label="Equity Share" value={+((p.equityShare) * 100).toFixed(0)} onChange={(v) => u(`partners.${i}.equityShare`, (v as number) / 100)} suffix="%" step={5} />
            </div>
          ))}
          <button
            onClick={() => updateDeal((d) => ({
              ...d,
              partners: [...d.partners, { id: Date.now().toString(), name: "New Partner", role: "lp", equityShare: 0, capitalContribution: 0 }],
            }))}
            className="w-full py-2 border border-dashed border-stone-700 rounded-lg text-stone-500 text-sm hover:border-amber-600 hover:text-amber-500 transition-all"
          >
            + Add Partner
          </button>
        </Section>
      </div>

      {/* ── Sensitivity ────────────────────────────────────────────────────── */}
      <div className="bg-stone-900 border border-stone-800 rounded-xl p-4">
        <div className="text-xs font-semibold text-stone-500 tracking-widest uppercase mb-4">
          Sensitivity (Scenario Adjustments)
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
          <div>
            <div className="flex justify-between text-xs text-stone-400 mb-1">
              <span>Cost Adjustment</span>
              <span className="font-mono text-amber-500">
                {deal.sensitivity.costAdj > 0 ? "+" : ""}{(deal.sensitivity.costAdj * 100).toFixed(0)}%
              </span>
            </div>
            <input
              type="range" min={-20} max={30} step={1}
              value={Math.round(deal.sensitivity.costAdj * 100)}
              onChange={(e) => u("sensitivity.costAdj", parseInt(e.target.value) / 100)}
              className="w-full accent-amber-600"
            />
            <div className="flex justify-between text-xs text-stone-600 mt-1">
              <span>-20%</span><span>0</span><span>+30%</span>
            </div>
          </div>
          <div>
            <div className="flex justify-between text-xs text-stone-400 mb-1">
              <span>Price / Revenue Adjustment</span>
              <span className="font-mono text-amber-500">
                {deal.sensitivity.priceAdj > 0 ? "+" : ""}{(deal.sensitivity.priceAdj * 100).toFixed(0)}%
              </span>
            </div>
            <input
              type="range" min={-20} max={20} step={1}
              value={Math.round(deal.sensitivity.priceAdj * 100)}
              onChange={(e) => u("sensitivity.priceAdj", parseInt(e.target.value) / 100)}
              className="w-full accent-amber-600"
            />
            <div className="flex justify-between text-xs text-stone-600 mt-1">
              <span>-20%</span><span>0</span><span>+20%</span>
            </div>
          </div>
        </div>
        {(deal.sensitivity.costAdj !== 0 || deal.sensitivity.priceAdj !== 0) && (
          <button
            onClick={() => updateDeal((d) => ({ ...d, sensitivity: { ...d.sensitivity, costAdj: 0, priceAdj: 0 } }))}
            className="mt-3 text-xs text-stone-600 hover:text-stone-400 transition-colors"
          >
            Reset to base case
          </button>
        )}
      </div>

      {/* ── Phases ─────────────────────────────────────────────────────────── */}
      {isBTS && (
        <div className="bg-stone-900 border border-stone-800 rounded-xl overflow-hidden">
          <div className="px-4 py-2.5 border-b border-stone-800 text-xs font-semibold text-stone-500 tracking-widest uppercase">
            Phases
          </div>
          <div className="p-4 space-y-3">
            {/* Unit grouping constraint */}
            <div className="flex items-center gap-4 px-1 pb-1 border-b border-stone-800">
              <span className="text-xs text-stone-500 shrink-0">Structural grouping:</span>
              <div className="flex items-center gap-2">
                <Inp
                  label="Units per building"
                  value={deal.unitGrouping?.groupSize ?? 1}
                  onChange={(v) => updateDeal((d) => ({ ...d, unitGrouping: { ...(d.unitGrouping ?? { groupSize: 1, minGroups: 1 }), groupSize: Math.max(1, Math.round(v)) } }))}
                />
                <Inp
                  label="Min buildings/phase"
                  value={deal.unitGrouping?.minGroups ?? 1}
                  onChange={(v) => updateDeal((d) => ({ ...d, unitGrouping: { ...(d.unitGrouping ?? { groupSize: 1, minGroups: 1 }), minGroups: Math.max(1, Math.round(v)) } }))}
                />
              </div>
              <span className="text-xs text-stone-600 italic">
                {(deal.unitGrouping?.groupSize ?? 1) > 1
                  ? `Units per phase must be a multiple of ${deal.unitGrouping.groupSize}`
                  : "No grouping constraint (detached units)"}
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {(deal.phases || []).map((p, i) => (
                <div key={p.id} className="bg-stone-800/50 rounded-lg p-3">
                  <div className="flex items-center justify-between mb-2">
                    <Inp value={p.name} onChange={(v) => u(`phases.${i}.name`, v)} type="text" className="flex-1 mr-2" />
                    {(deal.phases || []).length > 1 && (
                      <button onClick={() => updateDeal((d) => ({ ...d, phases: d.phases!.filter((_, j) => j !== i) }))} className="text-red-500 text-xs">×</button>
                    )}
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <Inp label="Units" value={p.units} onChange={(v) => u(`phases.${i}.units`, v)} />
                    <Inp label="Close Month" value={p.closeMonth} onChange={(v) => u(`phases.${i}.closeMonth`, v)} />
                    <Inp label="Base Price" value={p.basePrice} onChange={(v) => u(`phases.${i}.basePrice`, v)} prefix="$" />
                    <Inp label="Absorb (mos)" value={p.absorbMonths} onChange={(v) => u(`phases.${i}.absorbMonths`, v)} />
                    <Inp label="Hard Cost/Unit" value={p.hardCostPerUnit ?? ""} onChange={(v) => u(`phases.${i}.hardCostPerUnit`, v || null)} prefix="$" />
                  </div>
                  {(p.hardCostPerUnit ?? 0) > 0 && (
                    <div className="mt-1 text-xs text-stone-600">
                      Phase build cost: ${((p.hardCostPerUnit ?? 0) * p.units).toLocaleString()} — scales with unit count
                    </div>
                  )}
                </div>
              ))}
              <button
                onClick={() => updateDeal((d) => ({
                  ...d,
                  phases: [...(d.phases || []), { id: Date.now().toString(), name: `Phase ${(d.phases || []).length + 1}`, units: d.unitGrouping?.groupSize ?? 12, basePrice: 475000, closeMonth: 12, absorbMonths: 2 }],
                }))}
                className="flex items-center justify-center border border-dashed border-stone-700 rounded-lg text-stone-500 text-sm hover:border-amber-600 hover:text-amber-500 min-h-24 transition-all"
              >
                + Add Phase
              </button>
            </div>
          </div>
        </div>
      )}

      {isLD && (
        <div className="bg-stone-900 border border-stone-800 rounded-xl overflow-hidden">
          <div className="px-4 py-2.5 border-b border-stone-800 text-xs font-semibold text-stone-500 tracking-widest uppercase">Phases</div>
          <div className="p-4 space-y-3">
            {/* Lot grouping constraint */}
            <div className="flex items-center gap-4 px-1 pb-1 border-b border-stone-800">
              <span className="text-xs text-stone-500 shrink-0">Lot grouping:</span>
              <div className="flex items-center gap-2">
                <Inp
                  label="Lots per block"
                  value={deal.lotGrouping?.groupSize ?? 1}
                  onChange={(v) => updateDeal((d) => ({ ...d, lotGrouping: { ...(d.lotGrouping ?? { groupSize: 1, minGroups: 1 }), groupSize: Math.max(1, Math.round(v)) } }))}
                />
                <Inp
                  label="Min blocks/phase"
                  value={deal.lotGrouping?.minGroups ?? 1}
                  onChange={(v) => updateDeal((d) => ({ ...d, lotGrouping: { ...(d.lotGrouping ?? { groupSize: 1, minGroups: 1 }), minGroups: Math.max(1, Math.round(v)) } }))}
                />
              </div>
              <span className="text-xs text-stone-600 italic">
                {(deal.lotGrouping?.groupSize ?? 1) > 1
                  ? `Lots per phase must be a multiple of ${deal.lotGrouping.groupSize}`
                  : "No grouping constraint (independent lots)"}
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {(deal.ldPhases || []).map((p, i) => (
                <div key={p.id} className="bg-stone-800/50 rounded-lg p-3">
                  <div className="flex items-center justify-between mb-2">
                    <Inp value={p.name} onChange={(v) => u(`ldPhases.${i}.name`, v)} type="text" className="flex-1 mr-2" />
                    {(deal.ldPhases || []).length > 1 && (
                      <button onClick={() => updateDeal((d) => ({ ...d, ldPhases: d.ldPhases!.filter((_, j) => j !== i) }))} className="text-red-500 text-xs">×</button>
                    )}
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <Inp label="Lots" value={p.lots} onChange={(v) => u(`ldPhases.${i}.lots`, v)} />
                    <Inp label="Close Month" value={p.closeMonth} onChange={(v) => u(`ldPhases.${i}.closeMonth`, v)} />
                    <Inp label="Absorb (mos)" value={p.absorbMonths} onChange={(v) => u(`ldPhases.${i}.absorbMonths`, v)} />
                    <Inp label="Infra Cost/Lot" value={p.infraCostPerLot ?? ""} onChange={(v) => u(`ldPhases.${i}.infraCostPerLot`, v || null)} prefix="$" />
                  </div>
                  {(p.infraCostPerLot ?? 0) > 0 && (
                    <div className="mt-1 text-xs text-stone-600">
                      Phase infra cost: ${((p.infraCostPerLot ?? 0) * p.lots).toLocaleString()} — scales with lot count
                    </div>
                  )}
                </div>
              ))}
              <button
                onClick={() => updateDeal((d) => ({ ...d, ldPhases: [...(d.ldPhases || []), { id: Date.now().toString(), name: `Phase ${(d.ldPhases || []).length + 1}`, lots: d.lotGrouping?.groupSize ?? 25, closeMonth: 12, absorbMonths: 3 }] }))}
                className="flex items-center justify-center border border-dashed border-stone-700 rounded-lg text-stone-500 text-sm hover:border-amber-600 hover:text-amber-500 min-h-24 transition-all"
              >
                + Add Phase
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── Budget ─────────────────────────────────────────────────────────── */}
      <div className="bg-stone-900 border border-stone-800 rounded-xl overflow-hidden">
        <div className="px-4 py-2.5 border-b border-stone-800 text-xs font-semibold text-stone-500 tracking-widest uppercase">
          Budget Line Items
        </div>
        <div className="p-4">
          {(["land", "hard", "soft", "fee"] as const).map((cat) => {
            const items = (deal.costs || []).filter((c) => c.category === cat);
            if (!items.length) return null;
            const catTotal = items.reduce((s, c) => s + c.amount, 0);
            return (
              <div key={cat} className="mb-4">
                <div className="flex items-center justify-between py-1.5 mb-1">
                  <span className="text-xs font-semibold text-stone-500 uppercase tracking-wider">
                    {cat === "fee" ? "Fees" : cat + " costs"}
                  </span>
                  <span className="text-xs font-mono text-stone-600">
                    ${Math.round(catTotal).toLocaleString()}
                  </span>
                </div>
                {items.map((c) => {
                  const idx = deal.costs.indexOf(c);
                  return (
                    <div key={c.id} className="flex flex-wrap items-end gap-2 py-1.5 border-b border-stone-800/30">
                      <Inp value={c.name} onChange={(v) => u(`costs.${idx}.name`, v)} type="text" className="w-44 sm:w-52" placeholder="Name" />
                      <Inp value={c.amount} onChange={(v) => u(`costs.${idx}.amount`, v)} prefix="$" className="w-28 sm:w-32" />
                      <div>
                        <label className="block text-xs text-stone-500 mb-1">Start Mo.</label>
                        <Inp value={c.startMonth} onChange={(v) => u(`costs.${idx}.startMonth`, v)} className="w-16" />
                      </div>
                      <div>
                        <label className="block text-xs text-stone-500 mb-1">Duration</label>
                        <Inp value={c.duration} onChange={(v) => u(`costs.${idx}.duration`, v)} className="w-16" />
                      </div>
                      <select
                        value={c.category}
                        onChange={(e) => u(`costs.${idx}.category`, e.target.value)}
                        className="bg-stone-800 border border-stone-700 rounded px-2 py-1.5 text-xs text-stone-300 self-end"
                      >
                        <option value="land">Land</option>
                        <option value="hard">Hard</option>
                        <option value="soft">Soft</option>
                        <option value="fee">Fee</option>
                        <option value="financing">Financing</option>
                      </select>
                      <button
                        onClick={() => updateDeal((d) => ({ ...d, costs: d.costs.filter((_, j) => j !== idx) }))}
                        className="text-stone-600 hover:text-red-400 text-sm self-end pb-1.5"
                      >×</button>
                    </div>
                  );
                })}
              </div>
            );
          })}
          <button
            onClick={() => updateDeal((d) => ({
              ...d,
              costs: [...d.costs, { id: Date.now().toString(), name: "New Item", amount: 0, startMonth: 0, duration: 1, category: "soft" }],
            }))}
            className="w-full mt-2 py-2 border border-dashed border-stone-700 rounded-lg text-stone-500 text-sm hover:border-amber-600 hover:text-amber-500 transition-all"
          >
            + Add Line Item
          </button>
        </div>
      </div>

    </div>
  );
}
