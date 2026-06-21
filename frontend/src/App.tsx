import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ContextInspector } from "./screens/ContextInspector";
import { DecisionGraph } from "./screens/DecisionGraph";
import { Diff } from "./screens/Diff";
import { Rca } from "./screens/Rca";
import { Replay } from "./screens/Replay";
import { Settings } from "./screens/Settings";
import { TraceExplorer } from "./screens/TraceExplorer";
import { TraceTimeline } from "./screens/TraceTimeline";

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<TraceExplorer />} />
        <Route path="timeline" element={<TraceTimeline />} />
        <Route path="replay" element={<Replay />} />
        <Route path="context" element={<ContextInspector />} />
        <Route path="graph" element={<DecisionGraph />} />
        <Route path="diff" element={<Diff />} />
        <Route path="rca" element={<Rca />} />
        <Route path="settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
