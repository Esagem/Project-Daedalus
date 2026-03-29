"use client";

import { use, useEffect, useState, useCallback, useRef } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { Deal, DealModel, ScenarioResult } from "@/lib/types";
import { Logo } from "@/components/ui";
import { OverviewTab } from "./tabs/OverviewTab";
import { InputsTab } from "./tabs/InputsTab";
import { CashFlowTab } from "./tabs/CashFlowTab";
import { InvestorTab } from "./tabs/InvestorTab";
import { OptimizeTab } from "./tabs/OptimizeTab";
import { SnapshotsPanel } from "./SnapshotsPanel";

const DEAL_TYPE_LABELS: Record<string, string> = {
  buildToSell: "Build-to-Sell",
  buildToRent: "Build-to-Rent",
  valueAdd:    "Value-Add",
  landDev:     "Land Dev",
};

const TABS = [
  { id: "overview",  label: "Overview" },
  { id: "inputs",    label: "Inputs" },
  { id: "cashflow",  label: "Cash Flow" },
  { id: "investor",  label: "Investor View" },
  { id: "optimize",  label: "Optimize" },
] as const;

type TabId = (typeof TABS)[number]["id"];

export default function DealPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();

  const [deal, setDeal] = useState<Deal | null>(null);
  const [model, setModel] = useState<DealModel | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioResult[]>([]);
  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const [saving, setSaving] = useState(false);
  const [showSnapshots, setShowSnapshots] = useState(false);
  const saveTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Load deal on mount
  useEffect(() => {
    api.getDeal(id).then((d) => setDeal(d)).catch(() => router.push("/"));
  }, [id, router]);

  // Recalculate model whenever deal changes
  useEffect(() => {
    if (!deal) return;
    api.calculate(deal).then(setModel).catch(() => {});
    api.scenarios(deal).then(setScenarios).catch(() => {});
  }, [deal]);

  // Debounced save (500ms after last change)
  const scheduleSave = useCallback(
    (updated: Deal) => {
      if (saveTimer.current) clearTimeout(saveTimer.current);
      saveTimer.current = setTimeout(async () => {
        setSaving(true);
        try {
          await api.updateDeal(updated.id, updated);
        } finally {
          setSaving(false);
        }
      }, 500);
    },
    []
  );

  const updateDeal = useCallback(
    (fn: (d: Deal) => Deal) => {
      setDeal((prev) => {
        if (!prev) return prev;
        const next = fn({ ...prev });
        scheduleSave(next);
        return next;
      });
    },
    [scheduleSave]
  );

  if (!deal) {
    return (
      <div className="min-h-screen flex items-center justify-center text-stone-600 text-sm">
        Loading…
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-950 text-stone-100" style={{ fontFamily: "var(--font-dm-sans)" }}>
      {/* Header */}
      <header className="border-b border-stone-800 bg-stone-950 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => router.push("/")}
              className="flex items-center gap-2 hover:opacity-80 shrink-0"
            >
              <Logo />
              <span className="text-xs font-semibold tracking-widest text-stone-400 hidden sm:block">
                MONS CIVITAS
              </span>
            </button>
            <span className="text-stone-700 hidden sm:block">|</span>
            <span className="text-sm font-medium text-stone-300 truncate">
              {deal.name || "Untitled"}
            </span>
            <span className="text-xs px-2 py-0.5 rounded bg-stone-800 text-stone-500 shrink-0">
              {DEAL_TYPE_LABELS[deal.dealType]}
            </span>
          </div>
          <div className="flex items-center gap-3 shrink-0">
            {saving && <span className="text-xs text-stone-600">Saving…</span>}
            <button
              onClick={() => setShowSnapshots(true)}
              className="text-xs px-2.5 py-1 rounded-lg border border-stone-700 text-stone-400 hover:border-stone-600 hover:text-stone-200 transition-colors"
              title="Snapshots"
            >
              Snapshots
            </button>
          </div>
        </div>
        {/* Tabs */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex gap-1 overflow-x-auto">
          {TABS.map((t) => (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id)}
              className={`px-4 py-2 text-sm font-medium whitespace-nowrap rounded-t-lg transition-all ${
                activeTab === t.id
                  ? "bg-stone-900 text-amber-500 border-t-2 border-amber-600"
                  : "text-stone-500 hover:text-stone-300"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </header>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6">
        {activeTab === "overview"  && <OverviewTab  model={model} scenarios={scenarios} deal={deal} />}
        {activeTab === "inputs"    && <InputsTab    deal={deal} updateDeal={updateDeal} model={model} />}
        {activeTab === "cashflow"  && <CashFlowTab  model={model} />}
        {activeTab === "investor"  && <InvestorTab  model={model} scenarios={scenarios} deal={deal} />}
        {activeTab === "optimize"  && <OptimizeTab  deal={deal} model={model} updateDeal={updateDeal} />}
      </main>

      {showSnapshots && (
        <SnapshotsPanel dealId={id} onClose={() => setShowSnapshots(false)} />
      )}
    </div>
  );
}
