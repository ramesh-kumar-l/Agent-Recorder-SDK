// App shell: fixed dark sidebar with the 8 primary destinations + routed body.
import { NavLink, Outlet } from "react-router-dom";

const NAV: { to: string; label: string; end?: boolean }[] = [
  { to: "/", label: "Trace Explorer", end: true },
  { to: "/timeline", label: "Timeline" },
  { to: "/replay", label: "Replay" },
  { to: "/context", label: "Context Inspector" },
  { to: "/graph", label: "Decision Graph" },
  { to: "/diff", label: "Diff" },
  { to: "/rca", label: "Root Cause" },
  { to: "/settings", label: "Settings" },
];

export function Layout() {
  return (
    <div style={{ display: "flex", height: "100%" }}>
      <nav
        aria-label="Primary"
        style={{
          width: 220,
          flexShrink: 0,
          borderRight: "1px solid var(--border)",
          background: "var(--bg-elevated)",
          padding: "var(--space-4)",
        }}
      >
        <div
          style={{
            fontWeight: 700,
            letterSpacing: 0.3,
            marginBottom: "var(--space-5)",
          }}
        >
          <span style={{ color: "var(--accent)" }}>◆</span> Agent Recorder
        </div>
        <ul style={{ listStyle: "none", margin: 0, padding: 0 }}>
          {NAV.map((item) => (
            <li key={item.to}>
              <NavLink
                to={item.to}
                end={item.end}
                style={({ isActive }) => ({
                  display: "block",
                  padding: "8px 10px",
                  marginBottom: 2,
                  borderRadius: "var(--radius-sm)",
                  color: isActive ? "var(--text)" : "var(--text-muted)",
                  background: isActive ? "var(--accent-soft)" : "transparent",
                })}
              >
                {item.label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <main style={{ flex: 1, overflow: "auto", padding: "var(--space-5)" }}>
        <Outlet />
      </main>
    </div>
  );
}
