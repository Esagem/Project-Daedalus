"use client";

import { useState } from "react";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine,
} from "recharts";
import { Card, Metric } from "@/components/ui";
import { fmt, fmtK, pct } from "@/lib/fmt";
import type { Deal, DealModel, ScenarioResult } from "@/lib/types";

const DEAL_TYPE_LABELS: Record<string, string> = {
  buildToSell: "Build-to-Sell",
  buildToRent: "Build-to-Rent",
  valueAdd:    "Value-Add Acquisition",
  landDev:     "Land Development",
};

function ExportBar({ dealId }: { dealId: string }) {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState<string | null>(null);

  async function download(type: "xlsx" | "docx" | "pdf") {
    setLoading(type);
    setOpen(false);
    try {
      const res = await fetch(`/api/export/${dealId}/${type}`);
      if (!res.ok) throw new Error(await res.text());
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      const cd = res.headers.get("content-disposition") ?? "";
      const nameMatch = cd.match(/filename="([^"]+)"/);
      a.href = url;
      a.download = nameMatch?.[1] ?? `export.${type}`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setLoading(null);
    }
  }

  function openPrint() {
    window.open(`/deal/${dealId}/print`, "_blank");
  }

  return (
    <div className="flex items-center gap-2">
      <button
        onClick={openPrint}
        className="px-3 py-1.5 text-xs font-medium rounded-lg border border-stone-700 text-stone-300 hover:bg-stone-800 transition-colors"
      >
        Print Preview
      </button>
      <div className="relative">
        <button
          onClick={() => setOpen((v) => !v)}
          disabled={loading !== null}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg bg-amber-600 text-white hover:bg-amber-700 disabled:opacity-60 transition-colors"
        >
          {loading ? `Exporting ${loading.toUpperCase()}…` : "Export"}
          <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
          </svg>
        </button>
        {open && (
          <div className="absolute right-0 mt-1 w-44 bg-stone-900 border border-stone-700 rounded-lg shadow-xl z-50 overflow-hidden">
            {(["xlsx", "docx", "pdf"] as const).map((t) => (
              <button
                key={t}
                onClick={() => download(t)}
                className="w-full text-left px-4 py-2.5 text-sm text-stone-300 hover:bg-stone-800 flex items-center gap-3 transition-colors"
              >
                <span className="text-xs font-bold text-stone-500 w-10 uppercase">{t}</span>
                <span>
                  {t === "xlsx" ? "Pro Forma Spreadsheet" : t === "docx" ? "Executive Summary" : "Investor PDF"}
                </span>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export function InvestorTab({
  model,
  scenarios,
  deal,
}: {
  model: DealModel | null;
  scenarios: ScenarioResult[];
  deal: Deal;
}) {
  if (!model) return <div className="text-stone-600 text-sm">Calculating…</div>;

  const lp = model.partnerReturns?.find((p) => p.role === "lp");
  const intv = Math.max(1, Math.floor(model.cashFlow.length / 6));

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Branded Header */}
      <div className="bg-gradient-to-br from-stone-900 via-stone-900 to-stone-800 border border-stone-700 rounded-2xl p-6 sm:p-10">
        <div className="flex items-start justify-between gap-4 mb-6">
        <div className="flex items-center gap-3">
          <div
            className="w-10 h-10 rounded-lg bg-amber-600 flex items-center justify-center font-bold text-stone-950"
            style={{ fontFamily: "var(--font-dm-mono)" }}
          >
            MC
          </div>
          <div>
            <div className="text-sm font-semibold tracking-widest text-amber-500">MONS CIVITAS</div>
            <div className="text-xs text-stone-600 tracking-wide">INVESTMENT OPPORTUNITY</div>
          </div>
        </div>
        <ExportBar dealId={deal.id} />
        </div>
        <h1 className="text-3xl sm:text-4xl font-bold text-white mb-1">
          {deal.name || "Untitled Deal"}
        </h1>
        <p className="text-stone-400">
          {model.totalUnits > 1 ? `${model.totalUnits}-Unit ` : ""}
          {DEAL_TYPE_LABELS[deal.dealType]}
          {deal.location ? ` — ${deal.location}` : ""}
        </p>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          { label: "Total Revenue",  value: fmtK(model.totalRevenue) },
          { label: "Net Profit",     value: fmtK(model.netProfit), accent: true },
          { label: "Net Margin",     value: pct(model.margin) },
          { label: "Peak Capital",   value: fmtK(model.peakCapital) },
          ...(model.irr != null ? [{ label: "Project IRR", value: pct(model.irr) }] : []),
          { label: "Investor ROI",   value: lp?.roi != null ? pct(lp.roi) : "—", accent: true },
        ].map((m, i) => (
          <div key={i} className="bg-stone-900 border border-stone-800 rounded-xl p-4">
            <Metric {...m} large />
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Partner Returns */}
        <Card title="Returns by Partner">
          {model.partnerReturns?.map((p) => (
            <div key={p.id} className="mb-4 last:mb-0 pb-4 last:pb-0 border-b last:border-0 border-stone-800">
              <div className="flex items-center gap-2 mb-2">
                <span className={`text-xs px-2 py-0.5 rounded font-semibold ${p.role === "gp" ? "bg-amber-600/20 text-amber-500" : "bg-blue-600/20 text-blue-400"}`}>
                  {p.role.toUpperCase()}
                </span>
                <span className="text-sm font-semibold text-white">{p.name}</span>
              </div>
              <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm">
                {p.interest > 0 && (
                  <span className="text-stone-500">
                    Interest: <span className="font-mono text-stone-300">{fmtK(p.interest)}</span>
                  </span>
                )}
                <span className="text-stone-500">
                  Equity: <span className="font-mono text-stone-300">{fmtK(p.equity)}</span>
                </span>
                {p.fees > 0 && (
                  <span className="text-stone-500">
                    Fees: <span className="font-mono text-stone-300">{fmtK(p.fees)}</span>
                  </span>
                )}
                <span className="text-amber-500 font-semibold">
                  Total: <span className="font-mono">{fmt(p.total)}</span>
                </span>
                {p.roi != null && (
                  <span className="text-stone-500">
                    ROI: <span className="font-mono text-amber-500">{pct(p.roi)}</span>{" "}
                    ({pct(p.annualized)} ann.)
                  </span>
                )}
              </div>
            </div>
          ))}
        </Card>

        {/* Capital Deployment */}
        <Card title="Capital Deployment">
          <ResponsiveContainer width="100%" height={200}>
            <AreaChart data={model.cashFlow}>
              <defs>
                <linearGradient id="ig" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%"   stopColor="#d97706" stopOpacity={0.4} />
                  <stop offset="100%" stopColor="#d97706" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#292524" />
              <XAxis dataKey="label" tick={{ fill: "#78716c", fontSize: 10 }} interval={intv} />
              <YAxis tick={{ fill: "#78716c", fontSize: 10 }} tickFormatter={(v) => fmtK(v)} />
              <Tooltip
                contentStyle={{ background: "#1c1917", border: "1px solid #44403c", borderRadius: 8, fontSize: 12 }}
                formatter={(v: unknown) => [fmt(v as number)]}
              />
              <ReferenceLine y={0} stroke="#44403c" />
              <Area type="monotone" dataKey="deployed" stroke="#d97706" fill="url(#ig)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
          <div className="flex justify-between text-sm mt-3">
            <span className="text-stone-500">
              Total Project Cost: <span className="font-mono text-stone-300">{fmtK(model.totalDevCosts)}</span>
            </span>
            <span className="text-stone-500">
              Peak Needed: <span className="font-mono text-amber-500 font-bold">{fmtK(model.peakCapital)}</span>
            </span>
          </div>
          <div className="text-xs text-stone-600 mt-2 text-center">
            Phased revenue recycles into construction — investor never commits full project cost
          </div>
        </Card>
      </div>

      {/* Stress Test */}
      <Card title="Stress Test Scenarios">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-stone-700">
                {["Scenario", "Cost", "Price", "Net Profit", "Margin", "Inv. ROI", "Annualized"].map((h) => (
                  <th key={h} className="text-left py-2 px-2 text-xs text-stone-500 uppercase tracking-wider">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {scenarios.map((s, i) => {
                const slp = s.partnerReturns?.find((p) => p.role === "lp");
                return (
                  <tr
                    key={i}
                    className={`border-b border-stone-800/50 ${
                      i === 0 ? "bg-emerald-950/20" : i === scenarios.length - 1 ? "bg-red-950/20" : ""
                    }`}
                  >
                    <td className="py-2 px-2 font-medium text-stone-300">{s.name}</td>
                    <td className="py-2 px-2 font-mono text-stone-400">{s.costAdj ? "+" + pct(s.costAdj, 0) : "—"}</td>
                    <td className="py-2 px-2 font-mono text-stone-400">{s.priceAdj ? pct(s.priceAdj, 0) : "—"}</td>
                    <td className={`py-2 px-2 font-mono font-semibold ${s.netProfit > 0 ? "text-emerald-400" : "text-red-400"}`}>
                      {fmtK(s.netProfit)}
                    </td>
                    <td className="py-2 px-2 font-mono text-stone-300">{pct(s.margin)}</td>
                    <td className="py-2 px-2 font-mono text-amber-500">{slp?.roi != null ? pct(slp.roi) : "—"}</td>
                    <td className="py-2 px-2 font-mono text-stone-300">{slp?.annualized != null ? pct(slp.annualized) : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Footer */}
      <div className="text-center py-6 border-t border-stone-800">
        <div className="text-xs text-stone-600">
          Confidential — Mons Civitas — {new Date().getFullYear()}
        </div>
        <div className="text-xs text-stone-700 mt-1">
          This analysis is for informational purposes only and does not constitute financial advice.
        </div>
      </div>
    </div>
  );
}
