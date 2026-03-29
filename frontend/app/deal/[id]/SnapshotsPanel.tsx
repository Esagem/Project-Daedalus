"use client";

import { useEffect, useState, useRef } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { SnapshotItem } from "@/lib/types";

function relativeTime(isoStr: string): string {
  const diff = Date.now() - new Date(isoStr + "Z").getTime();
  const m = Math.floor(diff / 60_000);
  if (m < 1)  return "just now";
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}h ago`;
  const d = Math.floor(h / 24);
  return `${d}d ago`;
}

export function SnapshotsPanel({
  dealId,
  onClose,
}: {
  dealId: string;
  onClose: () => void;
}) {
  const router = useRouter();
  const [snapshots, setSnapshots] = useState<SnapshotItem[]>([]);
  const [loading,   setLoading]   = useState(true);
  const [saving,    setSaving]    = useState(false);
  const [name,      setName]      = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.listSnapshots(dealId)
      .then(setSnapshots)
      .catch(() => {})
      .finally(() => setLoading(false));
    setTimeout(() => inputRef.current?.focus(), 50);
  }, [dealId]);

  async function save() {
    const n = name.trim() || new Date().toLocaleString();
    setSaving(true);
    try {
      const snap = await api.createSnapshot(dealId, n);
      setSnapshots((prev) => [snap, ...prev]);
      setName("");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(snapId: string) {
    await api.deleteSnapshot(snapId);
    setSnapshots((prev) => prev.filter((s) => s.id !== snapId));
  }

  async function handleRestore(snapId: string) {
    if (!confirm("This creates a new deal from this snapshot. Continue?")) return;
    const newDeal = await api.restoreSnapshot(snapId);
    router.push(`/deal/${newDeal.id}`);
  }

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-stone-950/60 z-40"
        onClick={onClose}
      />

      {/* Panel */}
      <div className="fixed right-0 top-0 h-full w-80 bg-stone-900 border-l border-stone-800 z-50 flex flex-col shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between px-4 py-3 border-b border-stone-800">
          <h2 className="text-sm font-semibold text-stone-200">Snapshots</h2>
          <button
            onClick={onClose}
            className="text-stone-600 hover:text-stone-300 transition-colors"
            aria-label="Close"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Save new */}
        <div className="px-4 py-3 border-b border-stone-800">
          <div className="flex gap-2">
            <input
              ref={inputRef}
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && !saving && save()}
              placeholder="Snapshot name (optional)"
              className="flex-1 bg-stone-800 border border-stone-700 rounded-lg px-3 py-1.5 text-sm text-stone-100 placeholder-stone-600 focus:outline-none focus:border-amber-600"
            />
            <button
              onClick={save}
              disabled={saving}
              className="px-3 py-1.5 rounded-lg bg-amber-600 text-white text-xs font-medium hover:bg-amber-700 disabled:opacity-60 transition-colors shrink-0"
            >
              {saving ? "…" : "Save"}
            </button>
          </div>
          <p className="text-xs text-stone-600 mt-1.5">Captures the current deal state.</p>
        </div>

        {/* List */}
        <div className="flex-1 overflow-y-auto">
          {loading && (
            <div className="p-4 text-xs text-stone-600">Loading…</div>
          )}
          {!loading && snapshots.length === 0 && (
            <div className="p-4 text-xs text-stone-600">No snapshots yet.</div>
          )}
          {snapshots.map((s) => (
            <div
              key={s.id}
              className="px-4 py-3 border-b border-stone-800/60 group hover:bg-stone-800/30 transition-colors"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="text-sm font-medium text-stone-200 truncate">{s.name}</div>
                  <div className="text-xs text-stone-600 mt-0.5">{relativeTime(s.created_at)}</div>
                </div>
                <div className="flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity shrink-0">
                  <button
                    onClick={() => handleRestore(s.id)}
                    className="text-xs text-amber-500 hover:text-amber-400 transition-colors"
                  >
                    Restore
                  </button>
                  <button
                    onClick={() => handleDelete(s.id)}
                    className="text-xs text-stone-600 hover:text-red-400 transition-colors"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="px-4 py-3 border-t border-stone-800">
          <p className="text-xs text-stone-700">
            Restoring creates a new deal — it does not overwrite the current one.
          </p>
        </div>
      </div>
    </>
  );
}
