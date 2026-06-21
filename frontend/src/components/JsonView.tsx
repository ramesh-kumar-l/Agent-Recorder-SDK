// Read-only pretty JSON block. Keeps payload inspection consistent across the
// Context Inspector, Timeline detail and Diff screens.
export function JsonView({ value }: { value: unknown }) {
  return (
    <pre
      className="mono"
      style={{
        margin: 0,
        padding: "var(--space-3)",
        background: "var(--bg-elevated)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-sm)",
        overflow: "auto",
        fontSize: 12.5,
        maxHeight: 420,
      }}
    >
      {JSON.stringify(value, null, 2)}
    </pre>
  );
}
