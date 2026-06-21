// Small presentational states shared by every screen: loading, error, empty.
import type { ReactNode } from "react";
import type { ApiError } from "../api/client";

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div role="status" className="muted" style={{ padding: "var(--space-5)" }}>
      {label}
    </div>
  );
}

export function ErrorState({ error }: { error: ApiError }) {
  const hint =
    error.status === 0
      ? "Is the API running? Start it with: agent-recorder-server"
      : `HTTP ${error.status}`;
  return (
    <div
      role="alert"
      className="panel"
      style={{ borderColor: "var(--error)", color: "var(--error)" }}
    >
      <strong>Something went wrong.</strong>
      <div className="muted" style={{ marginTop: 6 }}>
        {error.message} · {hint}
      </div>
    </div>
  );
}

export function EmptyState({ children }: { children: ReactNode }) {
  return (
    <div
      className="panel muted"
      style={{ textAlign: "center", padding: "var(--space-6)" }}
    >
      {children}
    </div>
  );
}

// Renders the common {data,error,loading} async triple with sensible fallbacks.
export function Async<T>({
  state,
  children,
  empty,
}: {
  state: { data: T | null; error: ApiError | null; loading: boolean };
  children: (data: T) => ReactNode;
  empty?: ReactNode;
}) {
  if (state.loading) return <Spinner />;
  if (state.error) return <ErrorState error={state.error} />;
  if (state.data == null) return <EmptyState>{empty ?? "No data."}</EmptyState>;
  return <>{children(state.data)}</>;
}
