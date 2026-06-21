import { expect, test } from "@playwright/test";

// These run against a live UI (vite dev) proxying to a seeded Python API.
// CI seeds the store and starts agent-recorder-server before invoking Playwright
// (see .github/workflows/ci.yml and scripts/seed_store.py).

test("sidebar exposes all eight screens", async ({ page }) => {
  await page.goto("/");
  for (const label of [
    "Trace Explorer",
    "Timeline",
    "Replay",
    "Context Inspector",
    "Decision Graph",
    "Diff",
    "Root Cause",
    "Settings",
  ]) {
    await expect(page.getByRole("link", { name: label })).toBeVisible();
  }
});

test("explorer lists seeded traces and navigates to the timeline", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Trace Explorer" })).toBeVisible();
  const firstTrace = page.getByRole("link", { name: /support-agent\.run/ }).first();
  await expect(firstTrace).toBeVisible();
  await firstTrace.click();
  await expect(page.getByRole("heading", { name: "Timeline" })).toBeVisible();
});

test("settings reports the API as reachable", async ({ page }) => {
  await page.goto("/settings");
  await expect(page.getByText(/Status:/)).toBeVisible();
  await expect(page.getByText("ok")).toBeVisible();
});
