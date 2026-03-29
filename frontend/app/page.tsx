"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { createDefaultDeal } from "@/lib/defaults";
import { Logo } from "@/components/ui";
import { fmtK, pct } from "@/lib/fmt";
import type { DealListItem, Deal, PortfolioDeal } from "@/lib/types";

const DEAL_TYPES = {
  buildToSell: { name: "Build-to-Sell",        icon: "🏗️", desc: "Develop and sell units" },
  buildToRent: { name: "Build-to-Rent",         icon: "🏠", desc: "Develop and hold for rental income" },
  valueAdd:    { name: "Value-Add Acquisition", icon: "📈", desc: "Buy, improve, refi or sell" },
  landDev:     { name: "Land Development",      icon: "🗺️", desc: "Subdivide and sell lots" },
} as const;

type DealTypeKey = keyof typeof DEAL_TYPES;

function StatCard({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="bg-stone-900 border border-stone-800 rounded-xl p-4">
      <div className="text-xs text-stone-500 uppercase tracking-wider mb-1">{label}</div>
      <div className="text-xl font-bold font-mono text-white">{value}</div>
      {sub && <div className="text-xs text-stone-600 mt-0.5">{sub}</div>}
    </div>
  );
}

export default function Home() {
  const router = useRouter();
  const [deals, setDeals]       = useState<DealListItem[]>([]);
  const [portfolio, setPortfolio] = useState<PortfolioDeal[] | null>(null);
  const [loading, setLoading]   = useState(true);
  const [creating, setCreating] = useState(false);
  const [compareSet, setCompareSet] = useState<Set<string>>(new Set());
  const [compareMode, setCompareMode] = useState(false);

  useEffect(() => {
    api.listDeals()
      .then((ds) => {
        setDeals(ds);
        // Load portfolio metrics in background
        api.portfolio()
          .then(setPortfolio)
          .catch(() => {});
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleCreate = async (type: Deal["dealType"]) => {
    setCreating(true);
    try {
      const draft = createDefaultDeal(type);
      draft.name = "New " + DEAL_TYPES[type as DealTypeKey].name;
      const created = await api.createDeal(draft);
      router.push(`/deal/${created.id}`);
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (!confirm("Delete this deal?")) return;
    await api.deleteDeal(id);
    setDeals((prev) => prev.filter((d) => d.id !== id));
    setPortfolio((prev) => prev ? prev.filter((d) => d.id !== id) : prev);
  };

  const handleDuplicate = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    const copy = await api.duplicateDeal(id);
    router.push(`/deal/${copy.id}`);
  };

  const toggleCompare = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    setCompareSet((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else if (next.size < 2) {
        next.add(id);
      }
      return next;
    });
  };

  const launchCompare = () => {
    const [a, b] = [...compareSet];
    router.push(`/compare?a=${a}&b=${b}`);
  };

  // Portfolio aggregates
  const agg = portfolio
    ? portfolio.reduce(
        (acc, d) => {
          if (!d.model) return acc;
          return {
            revenue:    acc.revenue    + d.model.totalRevenue,
            profit:     acc.profit     + d.model.netProfit,
            capital:    acc.capital    + d.model.peakCapital,
            count:      acc.count      + 1,
          };
        },
        { revenue: 0, profit: 0, capital: 0, count: 0 }
      )
    : null;

  const byType = portfolio
    ? Object.entries(DEAL_TYPES).map(([key, t]) => ({
        ...t,
        key,
        count: portfolio.filter((d) => d.deal_type === key).length,
        profit: portfolio
          .filter((d) => d.deal_type === key && d.model)
          .reduce((s, d) => s + (d.model?.netProfit ?? 0), 0),
      })).filter((t) => t.count > 0)
    : [];

  return (
    <div
      className="min-h-screen px-4 py-10"
      style={{ fontFamily: "var(--font-dm-sans)" }}
    >
      <div className="w-full max-w-5xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-10">
          <div className="flex items-center gap-3">
            <Logo size="lg" />
            <div>
              <h1 className="text-2xl font-bold text-white">Mons Civitas</h1>
              <p className="text-sm text-stone-500">Deal Analyzer</p>
            </div>
          </div>
          {deals.length >= 2 && (
            <button
              onClick={() => { setCompareMode((v) => !v); setCompareSet(new Set()); }}
              className={`text-xs px-3 py-1.5 rounded-lg border transition-colors ${
                compareMode
                  ? "border-amber-600 bg-amber-600/10 text-amber-400"
                  : "border-stone-700 text-stone-500 hover:border-stone-600 hover:text-stone-300"
              }`}
            >
              {compareMode ? "Cancel Compare" : "Compare Deals"}
            </button>
          )}
        </div>

        {/* Compare banner */}
        {compareMode && (
          <div className="mb-6 rounded-xl border border-amber-600/40 bg-amber-600/10 px-4 py-3 flex items-center justify-between">
            <span className="text-sm text-amber-400">
              {compareSet.size === 0
                ? "Select two deals to compare"
                : compareSet.size === 1
                ? "Select one more deal"
                : "Ready to compare"}
            </span>
            {compareSet.size === 2 && (
              <button
                onClick={launchCompare}
                className="px-4 py-1.5 rounded-lg bg-amber-600 text-white text-sm font-medium hover:bg-amber-700 transition-colors"
              >
                Compare →
              </button>
            )}
          </div>
        )}

        {/* Portfolio stats */}
        {agg && agg.count > 0 && !compareMode && (
          <div className="mb-10">
            <h2 className="text-xs font-semibold text-stone-500 uppercase tracking-widest mb-3">
              Portfolio
            </h2>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
              <StatCard label="Active Deals"     value={String(agg.count)} />
              <StatCard label="Total Pipeline"   value={fmtK(agg.revenue)} sub="combined revenue" />
              <StatCard label="Total Net Profit" value={fmtK(agg.profit)}  sub={agg.revenue > 0 ? `${pct(agg.profit / agg.revenue)} blended` : undefined} />
              <StatCard label="Peak Capital"     value={fmtK(agg.capital)} sub="across all deals" />
            </div>
            {byType.length > 1 && (
              <div className="flex gap-3 flex-wrap">
                {byType.map((t) => (
                  <div key={t.key} className="text-xs text-stone-500 flex items-center gap-1.5">
                    <span>{t.icon}</span>
                    <span className="text-stone-400">{t.count}× {t.name}</span>
                    <span className="text-stone-600">({fmtK(t.profit)})</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Saved Deals */}
        {loading ? (
          <div className="text-stone-600 text-sm mb-8">Loading deals…</div>
        ) : deals.length > 0 ? (
          <div className="mb-10">
            <h2 className="text-xs font-semibold text-stone-500 uppercase tracking-widest mb-3">
              {compareMode ? "Select Deals to Compare" : "Saved Deals"}
            </h2>
            <div className="space-y-2">
              {deals.map((d) => {
                const pm = portfolio?.find((p) => p.id === d.id);
                const isSelected = compareSet.has(d.id);
                return (
                  <div
                    key={d.id}
                    onClick={() =>
                      compareMode ? toggleCompare({ stopPropagation: () => {} } as React.MouseEvent, d.id) : router.push(`/deal/${d.id}`)
                    }
                    className={`flex items-center justify-between rounded-xl px-4 py-3 transition-all cursor-pointer group border ${
                      isSelected && compareMode
                        ? "border-amber-600 bg-amber-600/10"
                        : "bg-stone-900 border-stone-800 hover:border-stone-700"
                    }`}
                  >
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-white truncate">
                          {d.name || "Untitled"}
                        </span>
                        <span className="text-xs px-1.5 py-0.5 rounded bg-stone-800 text-stone-500 shrink-0">
                          {DEAL_TYPES[d.deal_type as DealTypeKey]?.icon}{" "}
                          {DEAL_TYPES[d.deal_type as DealTypeKey]?.name}
                        </span>
                      </div>
                      <div className="flex items-center gap-4 mt-1">
                        {d.location && (
                          <span className="text-xs text-stone-600">{d.location}</span>
                        )}
                        {pm?.model && (
                          <>
                            <span className="text-xs text-stone-500">
                              Profit:{" "}
                              <span className={`font-mono ${pm.model.netProfit >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                                {fmtK(pm.model.netProfit)}
                              </span>
                            </span>
                            <span className="text-xs text-stone-500">
                              Margin:{" "}
                              <span className="font-mono text-stone-300">{pct(pm.model.margin)}</span>
                            </span>
                            {pm.model.irr != null && (
                              <span className="text-xs text-stone-500">
                                IRR:{" "}
                                <span className="font-mono text-amber-500">{pct(pm.model.irr)}</span>
                              </span>
                            )}
                          </>
                        )}
                      </div>
                    </div>
                    {!compareMode && (
                      <div className="flex items-center gap-3 opacity-0 group-hover:opacity-100 transition-opacity shrink-0">
                        <button
                          onClick={(e) => handleDuplicate(e, d.id)}
                          className="text-xs text-stone-500 hover:text-stone-300"
                        >
                          Clone
                        </button>
                        <button
                          onClick={(e) => { e.stopPropagation(); router.push(`/compare?a=${d.id}`); }}
                          className="text-xs text-stone-500 hover:text-amber-400"
                        >
                          Compare
                        </button>
                        <button
                          onClick={(e) => handleDelete(e, d.id)}
                          className="text-xs text-stone-600 hover:text-red-400"
                        >
                          Delete
                        </button>
                      </div>
                    )}
                    {compareMode && isSelected && (
                      <div className="w-4 h-4 rounded-full bg-amber-600 flex items-center justify-center shrink-0">
                        <svg className="w-2.5 h-2.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                        </svg>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        ) : null}

        {/* New Deal */}
        <h2 className="text-xs font-semibold text-stone-500 uppercase tracking-widest mb-3">
          New Deal
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {Object.entries(DEAL_TYPES).map(([id, t]) => (
            <button
              key={id}
              onClick={() => handleCreate(id as Deal["dealType"])}
              disabled={creating}
              className="bg-stone-900 border border-stone-800 rounded-xl p-4 hover:border-amber-600/50 hover:bg-stone-800/50 transition-all text-left disabled:opacity-50"
            >
              <div className="text-2xl mb-2">{t.icon}</div>
              <div className="text-sm font-semibold text-white">{t.name}</div>
              <div className="text-xs text-stone-500 mt-1">{t.desc}</div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
