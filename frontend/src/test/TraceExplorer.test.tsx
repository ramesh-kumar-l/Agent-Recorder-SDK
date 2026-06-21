import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { TraceExplorer } from "../screens/TraceExplorer";

function jsonResponse(body: unknown): Response {
  return { ok: true, status: 200, json: () => Promise.resolve(body) } as Response;
}

afterEach(() => vi.restoreAllMocks());

describe("TraceExplorer", () => {
  it("renders rows for each trace returned by the API", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse({
          traces: [
            {
              trace_id: "01J0",
              name: "support-agent.run",
              status: "error",
              started_at: "2026-06-21T00:00:00Z",
              ended_at: null,
              duration_ms: 12.3,
              span_count: 3,
            },
          ],
        }),
      ),
    );
    render(
      <MemoryRouter>
        <TraceExplorer />
      </MemoryRouter>,
    );
    await waitFor(() =>
      expect(screen.getByText("support-agent.run")).toBeInTheDocument(),
    );
    expect(screen.getByText("01J0")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("error");
  });

  it("shows an empty state when there are no traces", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ traces: [] })));
    render(
      <MemoryRouter>
        <TraceExplorer />
      </MemoryRouter>,
    );
    await waitFor(() =>
      expect(screen.getByText(/No traces recorded yet/i)).toBeInTheDocument(),
    );
  });
});
