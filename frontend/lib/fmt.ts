export const fmt = (n: number | null | undefined): string => {
  if (n == null) return "—";
  const neg = n < 0;
  return (neg ? "(" : "") + "$" + Math.abs(Math.round(n)).toLocaleString() + (neg ? ")" : "");
};

export const fmtK = (n: number | null | undefined): string => {
  if (n == null) return "—";
  const neg = n < 0;
  const abs = Math.abs(n);
  const val = abs >= 1e6 ? (abs / 1e6).toFixed(1) + "M" : Math.round(abs / 1e3) + "K";
  return (neg ? "-" : "") + "$" + val;
};

export const pct = (n: number | null | undefined, decimals = 1): string => {
  if (n == null) return "—";
  return (n * 100).toFixed(decimals) + "%";
};
