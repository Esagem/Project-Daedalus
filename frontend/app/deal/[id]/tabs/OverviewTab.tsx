"use client";

import {
  AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from "recharts";
import { Card, Metric } from "@/components/ui";
import { fmt, fmtK, pct } from "@/lib/fmt";
import type { Deal, DealModel, ScenarioResult } from "@/lib/types";

export function OverviewTab({
  model,
  scenarios,
  deal,
}: {
  model: DealModel | null;
  scenarios: ScenarioResult[];
  deal: Deal;
}) {
  if (!model) {
    return <div className="text-stone-600 text-sm">Calculating…</div>;
  }

  const lpReturn = model.partnerReturns?.find((p) => p.role === "lp");

  const sens = deal.sensitivity;
  const hasSens = sens.costAdj !== 0 || sens.priceAdj !== 0;

  const metrics = [
    { label: "Revenue",      value: fmtK(model.totalRevenue), sub: model.totalUnits > 0 ? model.totalUnits + " units" : undefined },
    { label: "Dev Costs",    value: fmtK(model.totalDevCosts) },
    { label: "Net Profit",   value: fmtK(model.netProfit), accent: true, sub: pct(model.margin) + " margin" },
    { label: "Peak Capital", value: fmtK(model.peakCapital), sub: pct(model.capEfficiency) + " of costs" },
    ...(model.irr != null
      ? [{ label: "Project IRR", value: pct(model.irr), accent: false }]
      : []),
    ...(lpReturn?.roi != null
      ? [{ label: "Investor ROI", value: pct(lpReturn.roi), accent: true, sub: pct(lpReturn.annualized) + " ann." }]
      : []),
  ];

  const tooltipStyle = {
    contentStyle: { background: "#1c1917", border: "1px solid #44403c", borderRadius: 8, fontSize: 12 },
    formatter: (v: unknown) => [fmt(v as number)],
  };

  const intv = Math.max(1, Math.floor(model.cashFlow.length / 8));

  return (
    <div className="space-y-6">
      {/* Sensitivity banner */}
      {hasSens && (
        <div className="flex items-center gap-2 bg-amber-950/40 border border-amber-800/50 rounded-lg px-4 py-2.5 text-sm text-amber-400">
          <span>⚠</span>
          <span>
            Sensitivity active:
            {sens.costAdj !== 0 && <> costs <strong>{sens.costAdj > 0 ? "+" : ""}{(sens.costAdj * 100).toFixed(0)}%</strong></>}
            {sens.priceAdj !== 0 && <> · price <strong>{sens.priceAdj > 0 ? "+" : ""}{(sens.priceAdj * 100).toFixed(0)}%</strong></>}
            . Adjust on the Inputs tab.
          </span>
        </div>
      )}

      {/* Key Metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {metrics.map((m, i) => (
          <div key={i} className="bg-stone-900 border border-stone-800 rounded-xl p-4">
            <Metric {...m} />
          </div>
        ))}
      </div>

      {/* Exit value callout for BTR/VA */}
      {model.exitValue != null && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div className="bg-stone-900 border border-stone-800 rounded-xl p-4">
            <Metric label="Exit Value" value={fmtK(model.exitValue)} />
          </div>
          {model.stabilizedNOI != null && (
            <div className="bg-stone-900 border border-stone-800 rounded-xl p-4">
              <Metric label="Stabilized NOI" value={fmtK(model.stabilizedNOI)} sub="annualized at exit" />
            </div>
          )}
          {model.holdCashFlow != null && (
            <div className="bg-stone-900 border border-stone-800 rounded-xl p-4">
              <Metric label="Hold Cash Flow" value={fmtK(model.holdCashFlow)} sub="cumulative operating" />
            </div>
          )}
        </div>
      )}


      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Capital Deployment Chart */}
        <Card title="Capital Deployed Over Time">
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={model.cashFlow}>
              <defs>
                <linearGradient id="dg" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%"   stopColor="#d97706" stopOpacity={0.3} />
                  <stop offset="100%" stopColor="#d97706" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#292524" />
              <XAxis dataKey="label" tick={{ fill: "#78716c", fontSize: 10 }} interval={intv} />
              <YAxis tick={{ fill: "#78716c", fontSize: 10 }} tickFormatter={(v) => fmtK(v)} />
              <Tooltip {...tooltipStyle} />
              <ReferenceLine y={model.peakCapital} stroke="#ef4444" strokeDasharray="5 5" />
              <ReferenceLine y={0} stroke="#44403c" />
              <Area type="monotone" dataKey="deployed" stroke="#d97706" fill="url(#dg)" strokeWidth={2} name="Deployed" />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        {/* Scenario Table */}
        <Card title="Scenario Comparison">
          <div className="overflow-x-auto">
            <table className="w-full text-xs sm:text-sm">
              <thead>
                <tr className="border-b border-stone-800">
                  {["Scenario", "Net Profit", "Margin", "Inv. ROI"].map((h) => (
                    <th key={h} className="text-left py-2 px-2 text-stone-500 uppercase tracking-wider font-medium text-xs">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {scenarios.map((s, i) => {
                  const lp = s.partnerReturns?.find((p) => p.role === "lp");
                  return (
                    <tr
                      key={i}
                      className={`border-b border-stone-800/50 ${
                        i === 0 ? "bg-emerald-950/20" : i === scenarios.length - 1 ? "bg-red-950/20" : ""
                      }`}
                    >
                      <td className="py-2 px-2 font-medium text-stone-300">{s.name}</td>
                      <td className={`py-2 px-2 font-mono ${s.netProfit > 0 ? "text-emerald-400" : "text-red-400"}`}>
                        {fmtK(s.netProfit)}
                      </td>
                      <td className="py-2 px-2 font-mono text-stone-400">{pct(s.margin)}</td>
                      <td className="py-2 px-2 font-mono text-amber-500">
                        {lp?.roi != null ? pct(lp.roi) : "—"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      {/* Partner Returns */}
      <Card title="Partner Returns">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {model.partnerReturns?.map((p) => (
            <div key={p.id} className="bg-stone-800/50 rounded-lg p-4">
              <div className="flex items-center gap-2 mb-3">
                <span
                  className={`text-xs px-2 py-0.5 rounded font-semibold ${
                    p.role === "gp" ? "bg-amber-600/20 text-amber-500" : "bg-blue-600/20 text-blue-400"
                  }`}
                >
                  {p.role.toUpperCase()}
                </span>
                <span className="text-sm font-semibold text-white">{p.name}</span>
              </div>
              {p.interest > 0 && (
                <div className="flex justify-between text-sm py-1">
                  <span className="text-stone-500">Interest</span>
                  <span className="font-mono text-stone-300">{fmtK(p.interest)}</span>
                </div>
              )}
              {p.orig > 0 && (
                <div className="flex justify-between text-sm py-1">
                  <span className="text-stone-500">Orig Fee</span>
                  <span className="font-mono text-stone-300">{fmtK(p.orig)}</span>
                </div>
              )}
              {p.fees > 0 && (
                <div className="flex justify-between text-sm py-1">
                  <span className="text-stone-500">Fees</span>
                  <span className="font-mono text-stone-300">{fmtK(p.fees)}</span>
                </div>
              )}
              <div className="flex justify-between text-sm py-1">
                <span className="text-stone-500">Equity ({pct(p.equityShare, 0)})</span>
                <span className="font-mono text-stone-300">{fmtK(p.equity)}</span>
              </div>
              <div className="flex justify-between text-sm py-2 border-t border-stone-700 mt-2 font-semibold">
                <span className="text-amber-500">Total</span>
                <span className="font-mono text-amber-500">{fmt(p.total)}</span>
              </div>
              {p.roi != null && (
                <div className="text-xs text-stone-500 mt-1">
                  ROI: {pct(p.roi)} | Ann: {pct(p.annualized)}
                </div>
              )}
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
