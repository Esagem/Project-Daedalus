"use client";

/**
 * Print-optimised investor view — rendered by Playwright for server-side PDF,
 * and usable directly with Ctrl+P / browser print.
 */
import { use, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Deal, DealModel, ScenarioResult } from "@/lib/types";
import { fmt, fmtK, pct } from "@/lib/fmt";

const DEAL_TYPE_LABELS: Record<string, string> = {
  buildToSell: "Build-to-Sell",
  buildToRent: "Build-to-Rent",
  valueAdd:    "Value-Add Acquisition",
  landDev:     "Land Development",
};

export default function PrintPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [deal, setDeal] = useState<Deal | null>(null);
  const [model, setModel] = useState<DealModel | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioResult[]>([]);

  useEffect(() => {
    api.getDeal(id).then((d) => {
      setDeal(d);
      return Promise.all([api.calculate(d), api.scenarios(d)]);
    }).then(([m, s]) => {
      setModel(m);
      setScenarios(s);
    }).catch(() => {});
  }, [id]);

  if (!deal || !model) {
    return <div className="p-8 text-stone-500 text-sm">Loading…</div>;
  }

  const lp = model.partnerReturns?.find((p) => p.role === "lp");

  return (
    <div className="print-page bg-white text-stone-900 min-h-screen p-8 max-w-4xl mx-auto">
      {/* Print controls (hidden when printing) */}
      <div className="no-print mb-6 flex items-center gap-3">
        <button
          onClick={() => window.print()}
          className="px-4 py-2 bg-amber-600 text-white rounded text-sm font-medium hover:bg-amber-700"
        >
          Print / Save as PDF
        </button>
        <button
          onClick={() => window.close()}
          className="px-4 py-2 bg-stone-100 text-stone-700 rounded text-sm hover:bg-stone-200"
        >
          Close
        </button>
      </div>

      {/* Header */}
      <div className="border-b-4 border-amber-600 pb-6 mb-8">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 bg-amber-600 rounded flex items-center justify-center font-bold text-white text-sm">
            MC
          </div>
          <div>
            <div className="text-xs font-bold tracking-widest text-amber-600">MONS CIVITAS</div>
            <div className="text-xs text-stone-400 tracking-wide">INVESTMENT OPPORTUNITY</div>
          </div>
        </div>
        <h1 className="text-3xl font-bold text-stone-900">{deal.name || "Untitled Deal"}</h1>
        <p className="text-stone-500 mt-1">
          {model.totalUnits > 0 ? `${model.totalUnits}-Unit ` : ""}
          {DEAL_TYPE_LABELS[deal.dealType]}
          {deal.location ? ` — ${deal.location}` : ""}
        </p>
      </div>

      {/* Key Metrics */}
      <section className="mb-8">
        <h2 className="section-title">Key Metrics</h2>
        <div className="metrics-grid">
          {[
            { label: "Total Revenue",  value: fmtK(model.totalRevenue) },
            { label: "Development Costs", value: fmtK(model.totalDevCosts) },
            { label: "Net Profit",     value: fmtK(model.netProfit), accent: true },
            { label: "Net Margin",     value: pct(model.margin), accent: true },
            { label: "Peak Capital",   value: fmtK(model.peakCapital) },
            ...(model.irr != null ? [{ label: "Project IRR", value: pct(model.irr) }] : []),
            ...(lp?.roi != null ? [
              { label: "Investor ROI",        value: pct(lp.roi), accent: true },
              { label: "Investor Annualized", value: pct(lp.annualized) },
            ] : []),
          ].map((m, i) => (
            <div key={i} className="metric-card">
              <div className="metric-label">{m.label}</div>
              <div className={`metric-value ${m.accent ? "text-amber-600" : ""}`}>{m.value}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Financing */}
      <section className="mb-8">
        <h2 className="section-title">Financing Structure</h2>
        <table className="detail-table">
          <tbody>
            {[
              ["Loan-to-Cost", `${(deal.financing.ltc * 100).toFixed(0)}%`],
              ["Interest Rate", `${(deal.financing.rate * 100).toFixed(2)}%`],
              ["Origination Points", `${(deal.financing.origPts * 100).toFixed(2)}%`],
              ["Max Loan", fmtK(model.totalDevCosts * deal.financing.ltc)],
              ["Origination Fee", fmt(model.origFee)],
              ["Total Interest", fmt(model.totalInterest)],
            ].map(([k, v]) => (
              <tr key={k}>
                <td className="detail-key">{k}</td>
                <td className="detail-val">{v}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {/* Partner Returns */}
      <section className="mb-8">
        <h2 className="section-title">Partner Distributions</h2>
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr className="bg-stone-100">
              {["Partner", "Role", "Equity", "Interest", "Fees", "Total Return", "ROI", "Annualized"].map((h) => (
                <th key={h} className="text-left p-2 text-xs font-semibold text-stone-500 border border-stone-200">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {model.partnerReturns?.map((p) => (
              <tr key={p.id} className="border border-stone-200">
                <td className="p-2 font-medium">{p.name}</td>
                <td className="p-2 text-xs">{p.role.toUpperCase()}</td>
                <td className="p-2 font-mono text-right">{pct(p.equityShare, 0)}</td>
                <td className="p-2 font-mono text-right">{p.interest > 0 ? fmtK(p.interest) : "—"}</td>
                <td className="p-2 font-mono text-right">{p.fees > 0 ? fmtK(p.fees) : "—"}</td>
                <td className="p-2 font-mono text-right font-bold text-amber-600">{fmt(p.total)}</td>
                <td className="p-2 font-mono text-right">{p.roi != null ? pct(p.roi) : "—"}</td>
                <td className="p-2 font-mono text-right">{p.annualized != null ? pct(p.annualized) : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {/* Stress Test */}
      <section className="mb-8">
        <h2 className="section-title">Stress Test Scenarios</h2>
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr className="bg-stone-100">
              {["Scenario", "Cost Adj", "Price Adj", "Net Profit", "Margin", "Inv. ROI", "Annualized"].map((h) => (
                <th key={h} className="text-left p-2 text-xs font-semibold text-stone-500 border border-stone-200">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {scenarios.map((s, i) => {
              const slp = s.partnerReturns?.find((p) => p.role === "lp");
              return (
                <tr key={i} className={`border border-stone-200 ${i === 0 ? "bg-green-50" : i === scenarios.length - 1 ? "bg-red-50" : ""}`}>
                  <td className="p-2 font-medium">{s.name}</td>
                  <td className="p-2 font-mono text-right">{s.costAdj ? `+${pct(s.costAdj, 0)}` : "—"}</td>
                  <td className="p-2 font-mono text-right">{s.priceAdj ? pct(s.priceAdj, 0) : "—"}</td>
                  <td className={`p-2 font-mono text-right font-bold ${s.netProfit > 0 ? "text-green-700" : "text-red-600"}`}>{fmtK(s.netProfit)}</td>
                  <td className="p-2 font-mono text-right">{pct(s.margin)}</td>
                  <td className="p-2 font-mono text-right">{slp?.roi != null ? pct(slp.roi) : "—"}</td>
                  <td className="p-2 font-mono text-right">{slp?.annualized != null ? pct(slp.annualized) : "—"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>

      {/* Footer */}
      <footer className="border-t border-stone-200 pt-4 mt-8 text-center text-xs text-stone-400">
        <p>Confidential — Mons Civitas — {new Date().getFullYear()}</p>
        <p>This analysis is for informational purposes only and does not constitute financial advice.</p>
      </footer>

      <style>{`
        @media print {
          .no-print { display: none !important; }
          body { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
          .print-page { padding: 0; }
        }
        .section-title {
          font-size: 11px; font-weight: 700; letter-spacing: 0.1em;
          text-transform: uppercase; color: #D97706;
          border-bottom: 2px solid #D97706; padding-bottom: 4px; margin-bottom: 12px;
        }
        .metrics-grid {
          display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px;
        }
        .metric-card {
          border: 1px solid #E7E5E4; border-radius: 8px; padding: 12px;
        }
        .metric-label { font-size: 10px; color: #78716C; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 4px; }
        .metric-value { font-size: 18px; font-weight: 700; font-family: monospace; }
        .detail-table { width: 60%; border-collapse: collapse; }
        .detail-key { padding: 6px 8px; font-size: 12px; color: #78716C; }
        .detail-val { padding: 6px 8px; font-size: 12px; font-weight: 600; font-family: monospace; text-align: right; }
        tr:nth-child(even) { background: #FAFAF9; }
      `}</style>
    </div>
  );
}
