"use client";

import { useState } from "react";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend,
} from "recharts";
import { api } from "@/lib/api";
import { fmt, fmtK, pct } from "@/lib/fmt";
import { Card } from "@/components/ui";
import type {
  Deal, DealModel, OptimizeObjective, OptimizeVariable,
  OptimizeConstraints, OptimizeResult,
} from "@/lib/types";

// ── Config ────────────────────────────────────────────────────────────────────

const OBJECTIVES: { id: OptimizeObjective; label: string; desc: string }[] = [
  { id: "maxProfit",        label: "Maximize Net Profit",        desc: "Find the highest absolute profit" },
  { id: "maxLPROI",         label: "Maximize Investor ROI",      desc: "Best return on LP peak capital" },
  { id: "maxIRR",           label: "Maximize Project IRR",       desc: "Highest time-adjusted return" },
  { id: "maxCapEfficiency", label: "Maximize Capital Efficiency",desc: "Most profit per dollar committed" },
  { id: "minPeakCapital",   label: "Minimize Peak Capital",      desc: "Least equity ever deployed" },
];

const VARIABLES: { id: OptimizeVariable; label: string; desc: string }[] = [
  { id: "lpEquity",    label: "LP Equity Share",         desc: "Vary LP/GP equity split (20% – 90%)" },
  { id: "origPts",     label: "Origination Points",      desc: "Vary lender fee from 0% – 3%" },
  { id: "phaseShift",  label: "Phase Delay",             desc: "Delay all phase close months 0–12 months (permits, market timing). BTS/Land Dev only." },
  { id: "absorbSpeed", label: "Absorption Speed",        desc: "Speed up or slow down sales absorption (0.5× – 2×). BTS/Land Dev only." },
  { id: "phaseBalance",label: "Phase Unit Distribution", desc: "Redistribute units across phases, total fixed. Requires Hard Cost/Unit set on phases so upfront cost impact is modeled correctly. BTS/Land Dev only." },
];

const VAR_FORMAT: Record<OptimizeVariable, (v: number) => string> = {
  lpEquity:    (v) => pct(v, 0),
  origPts:     (v) => pct(v, 2),
  phaseShift:  (v) => `+${Math.round(v)} mos`,
  absorbSpeed: (v) => `${v.toFixed(2)}×`,
  phaseBalance:(v) => fmt(v),
};

const DELTA_ROWS: { key: string; label: string; fmt: (v: number) => string }[] = [
  { key: "netProfit",     label: "Net Profit",          fmt: fmt },
  { key: "margin",        label: "Net Margin",           fmt: (v) => pct(v) },
  { key: "peakCapital",   label: "Peak Capital",         fmt: fmtK },
  { key: "capEfficiency", label: "Capital Efficiency",   fmt: (v) => pct(v) },
  { key: "irr",           label: "Project IRR",          fmt: (v) => pct(v) },
  { key: "lpROI",         label: "Investor ROI",         fmt: (v) => pct(v) },
  { key: "lpAnnualized",  label: "Investor Annualized",  fmt: (v) => pct(v) },
];


// ── Sub-components ────────────────────────────────────────────────────────────

function ObjectiveSelector({
  value, onChange,
}: {
  value: OptimizeObjective;
  onChange: (v: OptimizeObjective) => void;
}) {
  return (
    <div className="space-y-2">
      {OBJECTIVES.map((o) => (
        <label
          key={o.id}
          className={`flex items-start gap-3 p-3 rounded-lg border cursor-pointer transition-colors ${
            value === o.id
              ? "border-amber-600 bg-amber-600/10"
              : "border-stone-700 hover:border-stone-600"
          }`}
        >
          <input
            type="radio"
            name="objective"
            value={o.id}
            checked={value === o.id}
            onChange={() => onChange(o.id)}
            className="mt-0.5 accent-amber-600"
          />
          <div>
            <div className="text-sm font-medium text-stone-200">{o.label}</div>
            <div className="text-xs text-stone-500">{o.desc}</div>
          </div>
        </label>
      ))}
    </div>
  );
}

function VariableToggles({
  value, onChange,
}: {
  value: Set<OptimizeVariable>;
  onChange: (v: Set<OptimizeVariable>) => void;
}) {
  function toggle(id: OptimizeVariable) {
    const next = new Set(value);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    onChange(next);
  }
  return (
    <div className="space-y-2">
      {VARIABLES.map((v) => (
        <label
          key={v.id}
          className={`flex items-start gap-3 p-3 rounded-lg border cursor-pointer transition-colors ${
            value.has(v.id)
              ? "border-amber-600/60 bg-amber-600/10"
              : "border-stone-700 hover:border-stone-600"
          }`}
        >
          <input
            type="checkbox"
            checked={value.has(v.id)}
            onChange={() => toggle(v.id)}
            className="mt-0.5 accent-amber-600"
          />
          <div>
            <div className="text-sm font-medium text-stone-200">{v.label}</div>
            <div className="text-xs text-stone-500">{v.desc}</div>
          </div>
        </label>
      ))}
    </div>
  );
}

function ConstraintInputs({
  value, onChange,
}: {
  value: OptimizeConstraints;
  onChange: (v: OptimizeConstraints) => void;
}) {
  function set(key: keyof OptimizeConstraints, raw: string) {
    const num = raw === "" ? undefined : parseFloat(raw);
    onChange({ ...value, [key]: isNaN(num!) ? undefined : num });
  }
  const inp = "w-full bg-stone-800 border border-stone-700 rounded-lg px-3 py-2 text-sm text-stone-100 placeholder-stone-600 focus:outline-none focus:border-amber-600";
  return (
    <div className="space-y-3">
      <div>
        <label className="text-xs text-stone-500 block mb-1">Min Net Margin (%)</label>
        <input
          type="number" min={0} max={60} step={1} className={inp}
          placeholder="e.g. 20"
          value={value.minMargin !== undefined ? (value.minMargin * 100).toFixed(0) : ""}
          onChange={(e) => set("minMargin", e.target.value === "" ? "" : String(parseFloat(e.target.value) / 100))}
        />
      </div>
      <div>
        <label className="text-xs text-stone-500 block mb-1">Max Peak Capital ($K)</label>
        <input
          type="number" min={0} step={100} className={inp}
          placeholder="e.g. 5000"
          value={value.maxPeakCapital !== undefined ? (value.maxPeakCapital / 1000).toFixed(0) : ""}
          onChange={(e) => set("maxPeakCapital", e.target.value === "" ? "" : String(parseFloat(e.target.value) * 1000))}
        />
      </div>
      <div>
        <label className="text-xs text-stone-500 block mb-1">Min LP ROI (%)</label>
        <input
          type="number" min={0} max={200} step={1} className={inp}
          placeholder="e.g. 15"
          value={value.minLPROI !== undefined ? (value.minLPROI * 100).toFixed(0) : ""}
          onChange={(e) => set("minLPROI", e.target.value === "" ? "" : String(parseFloat(e.target.value) / 100))}
        />
      </div>
    </div>
  );
}


// ── Results ───────────────────────────────────────────────────────────────────

function DeltaTable({ result }: { result: OptimizeResult }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-stone-700">
            <th className="text-left py-2 px-2 text-xs text-stone-500 uppercase tracking-wider">Metric</th>
            <th className="text-right py-2 px-2 text-xs text-stone-500 uppercase tracking-wider">Original</th>
            <th className="text-right py-2 px-2 text-xs text-stone-500 uppercase tracking-wider">Optimized</th>
            <th className="text-right py-2 px-2 text-xs text-stone-500 uppercase tracking-wider">Change</th>
          </tr>
        </thead>
        <tbody>
          {DELTA_ROWS.map(({ key, label, fmt: f }) => {
            const d = result.delta[key];
            if (!d || (d.original == null && d.optimized == null)) return null;
            const improved = d.change != null && d.change !== 0;
            const positive = d.change != null && d.change > 0;
            const isMin = key === "peakCapital";
            const good = isMin ? !positive : positive;
            return (
              <tr key={key} className="border-b border-stone-800/60">
                <td className="py-2 px-2 text-stone-400">{label}</td>
                <td className="py-2 px-2 text-right font-mono text-stone-400">
                  {d.original != null ? f(d.original) : "—"}
                </td>
                <td className="py-2 px-2 text-right font-mono font-semibold text-white">
                  {d.optimized != null ? f(d.optimized) : "—"}
                </td>
                <td className={`py-2 px-2 text-right font-mono text-xs ${
                  !improved ? "text-stone-600" : good ? "text-emerald-400" : "text-red-400"
                }`}>
                  {improved && d.change != null
                    ? `${positive ? "+" : ""}${f(d.change)}`
                    : "—"}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function ChangesTable({ result }: { result: OptimizeResult }) {
  const entries = Object.entries(result.changes);
  if (!entries.length) return null;
  return (
    <div className="space-y-2">
      {entries.map(([varId, change]) => {
        const meta = VARIABLES.find((v) => v.id === varId);
        const fmtFn = VAR_FORMAT[varId as OptimizeVariable] ?? ((v: number) => v.toFixed(3));
        const { from, to, phases: phaseBreakdown } = change as { from: number; to: number; phases?: { name: string; from: number; to: number }[] };
        const changed = Math.abs(to - from) > 0.0001;

        return (
          <div key={varId} className="py-2 border-b border-stone-800/60 last:border-0">
            <div className="flex items-center justify-between">
              <span className="text-sm text-stone-400">{meta?.label ?? varId}</span>
              <div className="flex items-center gap-2 text-sm font-mono">
                <span className="text-stone-500">{fmtFn(from)}</span>
                <span className="text-stone-700">→</span>
                <span className={changed ? "text-amber-400 font-semibold" : "text-stone-400"}>
                  {fmtFn(to)}
                </span>
              </div>
            </div>
            {/* Per-phase unit breakdown */}
            {phaseBreakdown && phaseBreakdown.length > 0 && (
              <div className="mt-1.5 pl-3 space-y-0.5">
                {phaseBreakdown.map((ph) => {
                  const diff = ph.to - ph.from;
                  return (
                    <div key={ph.name} className="flex items-center justify-between text-xs text-stone-500">
                      <span>{ph.name}</span>
                      <span className="font-mono">
                        {ph.from} units →{" "}
                        <span className={diff !== 0 ? "text-amber-400" : "text-stone-500"}>
                          {ph.to} units
                        </span>
                        {diff !== 0 && (
                          <span className={diff > 0 ? "text-emerald-500 ml-1" : "text-red-400 ml-1"}>
                            ({diff > 0 ? "+" : ""}{diff})
                          </span>
                        )}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

function DeploymentChart({ result }: { result: OptimizeResult }) {
  const orig = result.original.cashFlow ?? [];
  const opt  = result.optimized.cashFlow ?? [];
  const len  = Math.max(orig.length, opt.length);
  const data = Array.from({ length: len }, (_, i) => ({
    label:     orig[i]?.label ?? opt[i]?.label ?? `M${i + 1}`,
    original:  orig[i]?.deployed ?? null,
    optimized: opt[i]?.deployed ?? null,
  }));
  const intv = Math.max(1, Math.floor(len / 6));
  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="gorig" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%"   stopColor="#78716c" stopOpacity={0.3} />
            <stop offset="100%" stopColor="#78716c" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="gopt" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%"   stopColor="#d97706" stopOpacity={0.4} />
            <stop offset="100%" stopColor="#d97706" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#292524" />
        <XAxis dataKey="label" tick={{ fill: "#78716c", fontSize: 10 }} interval={intv} />
        <YAxis tick={{ fill: "#78716c", fontSize: 10 }} tickFormatter={(v) => fmtK(v)} />
        <Tooltip
          contentStyle={{ background: "#1c1917", border: "1px solid #44403c", borderRadius: 8, fontSize: 12 }}
          formatter={(v: unknown, name: string) => [fmt(v as number), name === "original" ? "Original" : "Optimized"]}
        />
        <Legend
          formatter={(value) => value === "original" ? "Original" : "Optimized"}
          wrapperStyle={{ fontSize: 12, color: "#a8a29e" }}
        />
        <Area type="monotone" dataKey="original"  stroke="#78716c" fill="url(#gorig)" strokeWidth={1.5} strokeDasharray="4 3" dot={false} />
        <Area type="monotone" dataKey="optimized" stroke="#d97706" fill="url(#gopt)"  strokeWidth={2}   dot={false} />
      </AreaChart>
    </ResponsiveContainer>
  );
}


// ── Main tab ──────────────────────────────────────────────────────────────────

export function OptimizeTab({
  deal,
  model,
  updateDeal,
}: {
  deal: Deal;
  model: DealModel | null;
  updateDeal: (fn: (d: Deal) => Deal) => void;
}) {
  const [objective,   setObjective]   = useState<OptimizeObjective>("maxProfit");
  const [variables,   setVariables]   = useState<Set<OptimizeVariable>>(
    new Set<OptimizeVariable>(["lpEquity", "phaseShift"])
  );
  const [constraints, setConstraints] = useState<OptimizeConstraints>({});
  const [loading,     setLoading]     = useState(false);
  const [result,      setResult]      = useState<OptimizeResult | null>(null);
  const [error,       setError]       = useState<string | null>(null);

  async function runOptimize() {
    if (variables.size === 0) {
      setError("Select at least one variable to optimize.");
      return;
    }
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.optimize({
        deal,
        objective,
        variables: [...variables],
        constraints,
      });
      setResult(res);
      if (!res.success) setError(res.message);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Optimization failed");
    } finally {
      setLoading(false);
    }
  }

  function applyResult() {
    if (!result?.optimizedDeal) return;
    const od = result.optimizedDeal;
    updateDeal(() => od as Deal);
    setResult(null);
  }

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Title */}
      <div>
        <h2 className="text-lg font-semibold text-stone-100">Deal Optimizer</h2>
        <p className="text-sm text-stone-500 mt-1">
          Select an objective, choose which deal levers to optimize, set guardrails, and let the engine find the best structure. Only variables a developer actually controls are included — sale prices and lender LTC are fixed.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* ── Controls panel ─────────────────────────────────────────────── */}
        <div className="lg:col-span-1 space-y-6">
          <Card title="Objective">
            <ObjectiveSelector value={objective} onChange={setObjective} />
          </Card>

          <Card title="Variables to Optimize">
            <VariableToggles value={variables} onChange={setVariables} />
          </Card>

          <Card title="Guardrail Constraints">
            <ConstraintInputs value={constraints} onChange={setConstraints} />
            <p className="text-xs text-stone-600 mt-3">Leave blank to apply no constraint.</p>
          </Card>

          <button
            onClick={runOptimize}
            disabled={loading}
            className="w-full py-3 rounded-xl bg-amber-600 text-white font-semibold text-sm hover:bg-amber-700 disabled:opacity-60 transition-colors flex items-center justify-center gap-2"
          >
            {loading ? (
              <>
                <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none">
                  <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" strokeDasharray="31.4" strokeDashoffset="10" />
                </svg>
                Optimizing…
              </>
            ) : (
              "Run Optimizer"
            )}
          </button>

          {error && (
            <div className="rounded-lg bg-red-950/40 border border-red-800 p-3 text-sm text-red-400">
              {error}
            </div>
          )}
        </div>

        {/* ── Results panel ──────────────────────────────────────────────── */}
        <div className="lg:col-span-2 space-y-6">
          {!result && !loading && (
            <div className="flex items-center justify-center h-64 rounded-2xl border border-dashed border-stone-700 text-stone-600 text-sm">
              Configure and run the optimizer to see results here.
            </div>
          )}

          {loading && (
            <div className="flex flex-col items-center justify-center h-64 rounded-2xl border border-stone-800 gap-4">
              <svg className="animate-spin w-8 h-8 text-amber-600" viewBox="0 0 24 24" fill="none">
                <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" strokeDasharray="31.4" strokeDashoffset="10" />
              </svg>
              <div className="text-stone-500 text-sm">Running differential evolution…</div>
              <div className="text-stone-700 text-xs">This may take a few seconds</div>
            </div>
          )}

          {result && result.success && (
            <>
              {/* Status bar */}
              <div className="flex items-center justify-between rounded-xl bg-emerald-950/30 border border-emerald-800/50 px-4 py-3">
                <div className="flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full bg-emerald-400" />
                  <span className="text-sm text-emerald-400 font-medium">Optimization complete</span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-xs text-stone-500">{result.message}</span>
                  <button
                    onClick={applyResult}
                    className="px-3 py-1.5 text-xs font-medium rounded-lg bg-amber-600 text-white hover:bg-amber-700 transition-colors"
                  >
                    Apply to Deal
                  </button>
                </div>
              </div>

              {/* Parameter changes */}
              <Card title="Parameter Changes">
                <ChangesTable result={result} />
              </Card>

              {/* Metric comparison */}
              <Card title="Metric Comparison">
                <DeltaTable result={result} />
              </Card>

              {/* Capital deployment overlay */}
              <Card title="Capital Deployment — Original vs Optimized">
                <DeploymentChart result={result} />
                <div className="flex justify-between text-xs text-stone-600 mt-2">
                  <span>Original peak: <span className="font-mono text-stone-500">{fmtK(result.original.peakCapital)}</span></span>
                  <span>Optimized peak: <span className="font-mono text-amber-500">{fmtK(result.optimized.peakCapital)}</span></span>
                </div>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
