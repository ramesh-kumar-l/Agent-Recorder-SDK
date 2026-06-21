import type { Status } from "../api/types";

const COLORS: Record<string, string> = {
  ok: "var(--ok)",
  error: "var(--error)",
  timeout: "var(--warn)",
  cancelled: "var(--text-muted)",
  running: "var(--info)",
};

export function StatusBadge({ status }: { status: Status }) {
  const color = COLORS[status] ?? "var(--text-muted)";
  return (
    <span
      role="status"
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 6,
        padding: "2px 8px",
        borderRadius: 999,
        fontSize: 12,
        color,
        background: "color-mix(in srgb, var(--bg-panel) 70%, transparent)",
        border: `1px solid ${color}`,
      }}
    >
      <span
        aria-hidden
        style={{ width: 7, height: 7, borderRadius: 999, background: color }}
      />
      {status}
    </span>
  );
}
