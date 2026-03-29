import type { Deal, DealModel, DealListItem, ScenarioResult, OptimizeRequest, OptimizeResult, PortfolioDeal, SnapshotItem } from "./types";

const DEFAULT_SCENARIOS = [
  { name: "Base Case",   costAdj: 0,    priceAdj: 0 },
  { name: "Cost +5%",   costAdj: 0.05, priceAdj: 0 },
  { name: "Cost +10%",  costAdj: 0.10, priceAdj: 0 },
  { name: "Price -5%",  costAdj: 0,    priceAdj: -0.05 },
  { name: "Price -10%", costAdj: 0,    priceAdj: -0.10 },
  { name: "Worst Case", costAdj: 0.10, priceAdj: -0.10 },
];

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  listDeals: () => req<DealListItem[]>("/api/deals"),
  getDeal: (id: string) => req<Deal>(`/api/deals/${id}`),
  createDeal: (deal: Deal) => req<Deal>("/api/deals", { method: "POST", body: JSON.stringify(deal) }),
  updateDeal: (id: string, deal: Deal) => req<Deal>(`/api/deals/${id}`, { method: "PUT", body: JSON.stringify(deal) }),
  deleteDeal: (id: string) => req<void>(`/api/deals/${id}`, { method: "DELETE" }),
  duplicateDeal: (id: string) => req<Deal>(`/api/deals/${id}/duplicate`, { method: "POST" }),
  calculate: (deal: Deal) => req<DealModel>("/api/calculate", { method: "POST", body: JSON.stringify(deal) }),
  scenarios: (deal: Deal, scenarios = DEFAULT_SCENARIOS) =>
    req<ScenarioResult[]>("/api/scenarios", {
      method: "POST",
      body: JSON.stringify({ deal, scenarios }),
    }),
  optimize: (payload: OptimizeRequest) =>
    req<OptimizeResult>("/api/optimize", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  portfolio: () => req<PortfolioDeal[]>("/api/portfolio"),
  listSnapshots: (dealId: string) => req<SnapshotItem[]>(`/api/deals/${dealId}/snapshots`),
  createSnapshot: (dealId: string, name: string) =>
    req<SnapshotItem>(`/api/deals/${dealId}/snapshots`, {
      method: "POST",
      body: JSON.stringify({ name }),
    }),
  deleteSnapshot: (snapId: string) => req<void>(`/api/snapshots/${snapId}`, { method: "DELETE" }),
  restoreSnapshot: (snapId: string) => req<Deal>(`/api/snapshots/${snapId}/restore`, { method: "POST" }),
};

export { DEFAULT_SCENARIOS };
