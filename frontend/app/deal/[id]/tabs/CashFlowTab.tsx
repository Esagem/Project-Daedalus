"use client";

import {
  AreaChart, Area, BarChart, Bar, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from "recharts";
import { Card } from "@/components/ui";
import { fmt, fmtK } from "@/lib/fmt";
import type { DealModel } from "@/lib/types";

export function CashFlowTab({ model }: { model: DealModel | null }) {
  if (!model) return <div className="text-stone-600 text-sm">Calculating…</div>;

  const intv = Math.max(1, Math.floor(model.cashFlow.length / 8));
  const tooltipStyle = {
    contentStyle: { background: "#1c1917", border: "1px solid #44403c", borderRadius: 8, fontSize: 12 },
    formatter: (v: unknown) => [fmt(v as number)],
  };
  const axisProps = { tick: { fill: "#78716c", fontSize: 10 } };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Monthly Revenue vs Costs">
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={model.cashFlow}>
              <CartesianGrid strokeDasharray="3 3" stroke="#292524" />
              <XAxis dataKey="label" {...axisProps} interval={intv} />
              <YAxis {...axisProps} tickFormatter={(v) => fmtK(v)} />
              <Tooltip {...tooltipStyle} />
              <Bar dataKey="revenue" fill="#10b981" name="Revenue" radius={[2, 2, 0, 0]} />
              <Bar dataKey="costs"   fill="#ef4444" name="Costs"   radius={[2, 2, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>

        <Card title="Cumulative Position">
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={model.cashFlow}>
              <CartesianGrid strokeDasharray="3 3" stroke="#292524" />
              <XAxis dataKey="label" {...axisProps} interval={intv} />
              <YAxis {...axisProps} tickFormatter={(v) => fmtK(v)} />
              <Tooltip {...tooltipStyle} />
              <Line type="monotone" dataKey="cumRev"   stroke="#10b981" strokeWidth={2} dot={false} name="Revenue" />
              <Line type="monotone" dataKey="cumCosts" stroke="#ef4444" strokeWidth={2} dot={false} name="Costs" />
            </LineChart>
          </ResponsiveContainer>
        </Card>
      </div>

      <Card title="Loan Balance">
        <ResponsiveContainer width="100%" height={240}>
          <AreaChart data={model.cashFlow}>
            <defs>
              <linearGradient id="lb" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%"   stopColor="#6366f1" stopOpacity={0.4} />
                <stop offset="100%" stopColor="#6366f1" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#292524" />
            <XAxis dataKey="label" {...axisProps} interval={intv} />
            <YAxis {...axisProps} tickFormatter={(v) => fmtK(v)} />
            <Tooltip {...tooltipStyle} />
            <Area type="monotone" dataKey="endBal" stroke="#6366f1" fill="url(#lb)" strokeWidth={2} name="Balance" />
          </AreaChart>
        </ResponsiveContainer>
      </Card>

      {/* Monthly table */}
      <Card title="Monthly Detail">
        <div className="overflow-x-auto">
          <table className="w-full text-xs font-mono">
            <thead>
              <tr className="border-b border-stone-800 text-stone-500">
                {["Month", "Revenue", "Costs", "NCF", "Draw", "Interest", "Repay", "Loan Bal", "Deployed"].map((h) => (
                  <th key={h} className="text-right first:text-left py-2 px-2 font-medium whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {model.cashFlow.map((row) => (
                <tr key={row.month} className="border-b border-stone-800/30 hover:bg-stone-800/20">
                  <td className="py-1.5 px-2 text-stone-400">{row.label}</td>
                  <td className="py-1.5 px-2 text-right text-emerald-400">{row.revenue > 0 ? fmtK(row.revenue) : ""}</td>
                  <td className="py-1.5 px-2 text-right text-red-400">{row.costs > 0 ? fmtK(row.costs) : ""}</td>
                  <td className={`py-1.5 px-2 text-right font-semibold ${row.ncf >= 0 ? "text-emerald-400" : "text-red-400"}`}>{fmtK(row.ncf)}</td>
                  <td className="py-1.5 px-2 text-right text-stone-400">{row.draw > 0 ? fmtK(row.draw) : ""}</td>
                  <td className="py-1.5 px-2 text-right text-stone-500">{row.interest > 0 ? fmtK(row.interest) : ""}</td>
                  <td className="py-1.5 px-2 text-right text-stone-400">{row.repay < 0 ? fmtK(row.repay) : ""}</td>
                  <td className="py-1.5 px-2 text-right text-indigo-400">{row.endBal > 0 ? fmtK(row.endBal) : ""}</td>
                  <td className="py-1.5 px-2 text-right text-amber-500">{fmtK(row.deployed)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
