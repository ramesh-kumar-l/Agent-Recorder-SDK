import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "../api/client";

function mockFetch(status: number, body: unknown) {
  return vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    statusText: "x",
    json: () => Promise.resolve(body),
  } as Response);
}

afterEach(() => vi.restoreAllMocks());

describe("api client", () => {
  it("unwraps the traces array", async () => {
    vi.stubGlobal("fetch", mockFetch(200, { traces: [{ trace_id: "t1" }] }));
    const traces = await api.listTraces();
    expect(traces).toEqual([{ trace_id: "t1" }]);
  });

  it("raises ApiError with the server error message on 404", async () => {
    vi.stubGlobal("fetch", mockFetch(404, { error: "trace not found: x" }));
    await expect(api.getTrace("x")).rejects.toMatchObject({
      name: "ApiError",
      status: 404,
      message: "trace not found: x",
    });
  });

  it("wraps network failures as ApiError(status 0)", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("down")));
    const err = await api.health().catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(0);
  });
});
