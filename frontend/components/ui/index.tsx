"use client";

// ── Card ─────────────────────────────────────────────────────────────────────

export function Card({
  title,
  children,
  className = "",
}: {
  title?: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={`bg-stone-900 border border-stone-800 rounded-xl overflow-hidden ${className}`}>
      {title && (
        <div className="px-4 py-2.5 border-b border-stone-800 text-xs font-semibold text-stone-500 tracking-widest uppercase">
          {title}
        </div>
      )}
      <div className="p-4">{children}</div>
    </div>
  );
}

// ── Metric ───────────────────────────────────────────────────────────────────

export function Metric({
  label,
  value,
  sub,
  accent,
  large,
}: {
  label: string;
  value: string;
  sub?: string;
  accent?: boolean;
  large?: boolean;
}) {
  return (
    <div className={large ? "text-center" : ""}>
      <div className="text-xs text-stone-500 uppercase tracking-wider mb-1">{label}</div>
      <div
        className={`font-bold font-mono ${large ? "text-xl sm:text-2xl" : "text-lg"} ${accent ? "text-amber-500" : "text-white"}`}
        style={{ fontFamily: "var(--font-dm-mono)" }}
      >
        {value}
      </div>
      {sub && <div className="text-xs text-stone-600 mt-0.5">{sub}</div>}
    </div>
  );
}

// ── Inp ──────────────────────────────────────────────────────────────────────

export function Inp({
  label,
  value,
  onChange,
  prefix,
  suffix,
  step,
  type = "number",
  className = "",
  placeholder,
}: {
  label?: string;
  value: string | number;
  onChange: (v: number | string) => void;
  prefix?: string;
  suffix?: string;
  step?: number;
  type?: "number" | "text";
  className?: string;
  placeholder?: string;
}) {
  return (
    <div className={className}>
      {label && <label className="block text-xs text-stone-500 mb-1">{label}</label>}
      <div className="flex items-center bg-stone-800 border border-stone-700 rounded-lg overflow-hidden focus-within:border-stone-500 transition-colors">
        {prefix && <span className="pl-2.5 text-stone-500 text-xs shrink-0">{prefix}</span>}
        <input
          type={type}
          value={value}
          placeholder={placeholder}
          step={step}
          onChange={(e) =>
            onChange(type === "number" ? parseFloat(e.target.value) || 0 : e.target.value)
          }
          className="w-full bg-transparent px-2.5 py-1.5 text-sm text-white outline-none"
          style={{ fontFamily: "var(--font-dm-mono)" }}
        />
        {suffix && <span className="pr-2.5 text-stone-500 text-xs shrink-0">{suffix}</span>}
      </div>
    </div>
  );
}

// ── Logo ─────────────────────────────────────────────────────────────────────

export function Logo({ size = "sm" }: { size?: "sm" | "lg" }) {
  const sz = size === "lg" ? "w-12 h-12 text-lg rounded-lg" : "w-8 h-8 text-xs rounded";
  return (
    <div
      className={`${sz} bg-amber-600 flex items-center justify-center font-bold text-stone-950 shrink-0`}
      style={{ fontFamily: "var(--font-dm-mono)" }}
    >
      MC
    </div>
  );
}
