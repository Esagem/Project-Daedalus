"use client";

import { useEffect, useState, Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend,
} from "recharts";
import { api } from "@/lib/api";
import { fmt, fmtK, pct } from "@/lib/fmt";
import { Logo } from "@/components/ui";
import type { Deal, DealModel, DealListItem } from "@/lib/types";

const DEAL_TYPE_LABELS: Record<string, string> = {
  buildToSell: "Build-to-Sell",
  buildToRent: "Build-to-Rent",
  valueAdd:    "Value-Add Acquisition",
  landDev:     "Land Development",
};

interface DealSlot {
  id: string;
  deal: Deal | null;
  model: DealModel | null;
  loading: boolean;
}

function empty(id = ""): DealSlot {
  return { id, deal: null, model: null, loading: false };
}

const METRICS: { key: keyof DealModel; label: string; fmt: (v: number) => string; accent?: boolean }[] = [
  { key: "totalRevenue",   label: "Total Revenue",        fmt: fmtK },
  { key: "totalDevCosts",  label: "Total Dev Costs",      fmt: fmtK },
  { key: "netProfit",      label: "Net Profit",           fmt: fmtK, accent: true },
  { key: "margin",         label: "Net Margin",           fmt: pct,  accent: true },
  { key: "peakCapital",    label: "Peak Capital",         fmt: fmtK },
  { key: "capEfficiency",  label: "Capital Efficiency",   fmt: pct },
  { key: "irr",            label: "Project IRR",          fmt: pct },
  { key: "totalInterest",  label: "Total Interest",       fmt: fmtK },
];

function DealSelector({
  allDeals, value, onChange, label,
}: {
  allDeals: DealListItem[];
  value: string;
  onChange: (id: string) => void;
  label: string;
}) {
  return (
    <div>
      <label className="text-xs text-stone-500 block mb-1">{label}</label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full bg-stone-800 border border-stone-700 rounded-lg px-3 py-2 text-sm text-stone-100 focus:outline-none focus:border-amber-600"
      >
        <option value="">— select a deal —</option>
        {allDeals.map((d) => (
          <option key={d.id} value={d.id}>
            {d.name || "Untitled"} ({DEAL_TYPE_LABELS[d.deal_type] ?? d.deal_type})
          </option>
        ))}
      </select>
    </div>
  );
}

function MetricValue({ v, other, lowerBetter = false }: { v: number | null | undefined; other: number | null | undefined; lowerBetter?: boolean }) {
  if (v == null) return <span className="text-stone-600">—</span>;
  const metric = METRICS[0]; // just used for fmt fallback; pass fmt separately
  const hasOther = other != null;
  const better = hasOther && (lowerBetter ? v < other : v > other);
  const worse  = hasOther && (lowerBetter ? v > other : v < other);
  return (
    <span className={better ? "text-emerald-400" : worse ? "text-red-400" : "text-white"}>
      {v}
    </span>
  );
}

function CompareContent() {
  const router = useRouter();
  const params = useSearchParams();

  const [allDeals, setAllDeals] = useState<DealListItem[]>([]);
  const [slotA, setSlotA] = useState<DealSlot>(empty(params.get("a") ?? ""));
  const [slotB, setSlotB] = useState<DealSlot>(empty(params.get("b") ?? ""));

  useEffect(() => {
    api.listDeals().then(setAllDeals).catch(() => {});
  }, []);

  async function loadSlot(id: string, setter: (s: DealSlot) => void) {
    if (!id) { setter(empty()); return; }
    setter({ id, deal: null, model: null, loading: true });
    try {
      const deal = await api.getDeal(id);
      const model = await api.calculate(deal);
      setter({ id, deal, model, loading: false });
    } catch {
      setter({ id, deal: null, model: null, loading: false });
    }
  }

  useEffect(() => { if (slotA.id) loadSlot(slotA.id, setSlotA); }, [slotA.id]);
  useEffect(() => { if (slotB.id) loadSlot(slotB.id, setSlotB); }, [slotB.id]);

  function selectA(id: string) {
    const url = new URL(window.location.href);
    url.searchParams.set("a", id);
    if (slotB.id) url.searchParams.set("b", slotB.id);
    window.history.replaceState({}, "", url.toString());
    setSlotA(empty(id));
  }
  function selectB(id: string) {
    const url = new URL(window.location.href);
    url.searchParams.set("b", id);
    if (slotA.id) url.searchParams.set("a", slotA.id);
    window.history.replaceState({}, "", url.toString());
    setSlotB(empty(id));
  }

  const bothLoaded = slotA.model && slotB.model;

  // Build overlaid capital deployment chart data
  const chartData = (() => {
    if (!slotA.model || !slotB.model) return [];
    const len = Math.max(slotA.model.cashFlow.length, slotB.model.cashFlow.length);
    return Array.from({ length: len }, (_, i) => ({
      label:   slotA.model!.cashFlow[i]?.label ?? slotB.model!.cashFlow[i]?.label ?? `M${i + 1}`,
      dealA:   slotA.model!.cashFlow[i]?.deployed ?? null,
      dealB:   slotB.model!.cashFlow[i]?.deployed ?? null,
    }));
  })();

  const intv = Math.max(1, Math.floor(chartData.length / 8));

  return (
    <div className="min-h-screen bg-stone-950 text-stone-100" style={{ fontFamily: "var(--font-dm-sans)" }}>
      {/* Header */}
      <header className="border-b border-stone-800 sticky top-0 z-50 bg-stone-950">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex items-center gap-3">
          <button onClick={() => router.push("/")} className="hover:opacity-80">
            <Logo />
          </button>
          <span className="text-stone-700">|</span>
          <span className="text-sm font-medium text-stone-400">Deal Comparison</span>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-8">
        {/* Selectors */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <DealSelector allDeals={allDeals} value={slotA.id} onChange={selectA} label="Deal A" />
          <DealSelector allDeals={allDeals} value={slotB.id} onChange={selectB} label="Deal B" />
        </div>

        {/* Loading */}
        {(slotA.loading || slotB.loading) && (
          <div className="text-stone-600 text-sm">Loading…</div>
        )}

        {/* Results */}
        {bothLoaded && (
          <>
            {/* Deal name headers */}
            <div className="grid grid-cols-3 gap-4">
              <div />
              <div className="bg-stone-900 border border-stone-800 rounded-xl p-4 text-center">
                <div className="text-xs text-amber-500 font-semibold tracking-wider mb-1">DEAL A</div>
                <div className="font-semibold text-white">{slotA.deal?.name || "Untitled"}</div>
                <div className="text-xs text-stone-500 mt-0.5">
                  {DEAL_TYPE_LABELS[slotA.deal!.dealType]}{slotA.deal?.location ? ` — ${slotA.deal.location}` : ""}
                </div>
              </div>
              <div className="bg-stone-900 border border-stone-800 rounded-xl p-4 text-center">
                <div className="text-xs text-blue-400 font-semibold tracking-wider mb-1">DEAL B</div>
                <div className="font-semibold text-white">{slotB.deal?.name || "Untitled"}</div>
                <div className="text-xs text-stone-500 mt-0.5">
                  {DEAL_TYPE_LABELS[slotB.deal!.dealType]}{slotB.deal?.location ? ` — ${slotB.deal.location}` : ""}
                </div>
              </div>
            </div>

            {/* Metrics table */}
            <div className="bg-stone-900 border border-stone-800 rounded-2xl overflow-hidden">
              <div className="px-4 py-3 border-b border-stone-800">
                <h2 className="text-xs font-semibold text-stone-500 uppercase tracking-widest">Key Metrics</h2>
              </div>
              <div className="divide-y divide-stone-800">
                {METRICS.map(({ key, label, fmt: f, accent }) => {
                  const va = slotA.model![key] as number | undefined;
                  const vb = slotB.model![key] as number | undefined;
                  if (va == null && vb == null) return null;
                  const lowerBetter = key === "peakCapital" || key === "totalInterest";
                  const aBetter = va != null && vb != null && (lowerBetter ? va < vb : va > vb);
                  const bBetter = va != null && vb != null && (lowerBetter ? vb < va : vb > va);
                  return (
                    <div key={key} className="grid grid-cols-3 gap-4 px-4 py-3 items-center">
                      <span className="text-sm text-stone-400">{label}</span>
                      <div className={`text-right font-mono font-semibold ${aBetter ? "text-emerald-400" : bBetter ? "text-stone-400" : accent ? "text-amber-400" : "text-white"}`}>
                        {va != null ? f(va) : "—"}
                        {aBetter && <span className="ml-1 text-xs text-emerald-500">↑</span>}
                      </div>
                      <div className={`text-right font-mono font-semibold ${bBetter ? "text-emerald-400" : aBetter ? "text-stone-400" : accent ? "text-amber-400" : "text-white"}`}>
                        {vb != null ? f(vb) : "—"}
                        {bBetter && <span className="ml-1 text-xs text-emerald-500">↑</span>}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Partner returns comparison */}
            {(slotA.model!.partnerReturns?.length > 0 || slotB.model!.partnerReturns?.length > 0) && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {[{ slot: slotA, color: "amber", label: "Deal A" }, { slot: slotB, color: "blue", label: "Deal B" }].map(({ slot, color, label }) => (
                  <div key={label} className="bg-stone-900 border border-stone-800 rounded-2xl overflow-hidden">
                    <div className={`px-4 py-3 border-b border-stone-800 text-xs font-semibold tracking-wider ${color === "amber" ? "text-amber-500" : "text-blue-400"}`}>
                      {label} — Partner Returns
                    </div>
                    <div className="p-4 space-y-3">
                      {slot.model!.partnerReturns?.map((p) => (
                        <div key={p.id} className="text-sm">
                          <div className="flex items-center gap-2 mb-1">
                            <span className={`text-xs px-1.5 py-0.5 rounded font-semibold ${p.role === "gp" ? "bg-amber-600/20 text-amber-500" : "bg-blue-600/20 text-blue-400"}`}>
                              {p.role.toUpperCase()}
                            </span>
                            <span className="font-medium text-white">{p.name}</span>
                          </div>
                          <div className="flex gap-4 text-xs text-stone-500">
                            <span>Total: <span className="font-mono text-amber-400 font-semibold">{fmt(p.total)}</span></span>
                            {p.roi != null && <span>ROI: <span className="font-mono text-stone-300">{pct(p.roi)}</span></span>}
                            {p.annualized != null && <span>Ann: <span className="font-mono text-stone-300">{pct(p.annualized)}</span></span>}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* Capital deployment overlay */}
            <div className="bg-stone-900 border border-stone-800 rounded-2xl p-6">
              <h2 className="text-xs font-semibold text-stone-500 uppercase tracking-widest mb-4">
                Capital Deployment — Overlaid
              </h2>
              <ResponsiveContainer width="100%" height={260}>
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="ca" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%"   stopColor="#d97706" stopOpacity={0.3} />
                      <stop offset="100%" stopColor="#d97706" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="cb" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%"   stopColor="#60a5fa" stopOpacity={0.3} />
                      <stop offset="100%" stopColor="#60a5fa" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#292524" />
                  <XAxis dataKey="label" tick={{ fill: "#78716c", fontSize: 10 }} interval={intv} />
                  <YAxis tick={{ fill: "#78716c", fontSize: 10 }} tickFormatter={(v) => fmtK(v)} />
                  <Tooltip
                    contentStyle={{ background: "#1c1917", border: "1px solid #44403c", borderRadius: 8, fontSize: 12 }}
                    formatter={(v: unknown, name: string) => [fmt(v as number), name === "dealA" ? (slotA.deal?.name ?? "Deal A") : (slotB.deal?.name ?? "Deal B")]}
                  />
                  <Legend
                    formatter={(value) => value === "dealA" ? (slotA.deal?.name ?? "Deal A") : (slotB.deal?.name ?? "Deal B")}
                    wrapperStyle={{ fontSize: 12, color: "#a8a29e" }}
                  />
                  <Area type="monotone" dataKey="dealA" stroke="#d97706" fill="url(#ca)" strokeWidth={2} dot={false} />
                  <Area type="monotone" dataKey="dealB" stroke="#60a5fa" fill="url(#cb)" strokeWidth={2} dot={false} />
                </AreaChart>
              </ResponsiveContainer>
              <div className="flex justify-between text-xs text-stone-600 mt-2">
                <span className="text-amber-500/80">A peak: <span className="font-mono">{fmtK(slotA.model!.peakCapital)}</span></span>
                <span className="text-blue-400/80">B peak: <span className="font-mono">{fmtK(slotB.model!.peakCapital)}</span></span>
              </div>
            </div>

            {/* Action buttons */}
            <div className="flex gap-3 justify-center">
              <button
                onClick={() => router.push(`/deal/${slotA.id}`)}
                className="px-4 py-2 rounded-xl border border-amber-600/40 text-amber-400 text-sm hover:bg-amber-600/10 transition-colors"
              >
                Open Deal A →
              </button>
              <button
                onClick={() => router.push(`/deal/${slotB.id}`)}
                className="px-4 py-2 rounded-xl border border-blue-500/40 text-blue-400 text-sm hover:bg-blue-500/10 transition-colors"
              >
                Open Deal B →
              </button>
            </div>
          </>
        )}
      </main>
    </div>
  );
}

export default function ComparePage() {
  return (
    <Suspense fallback={<div className="min-h-screen flex items-center justify-center text-stone-600 text-sm">Loading…</div>}>
      <CompareContent />
    </Suspense>
  );
}
