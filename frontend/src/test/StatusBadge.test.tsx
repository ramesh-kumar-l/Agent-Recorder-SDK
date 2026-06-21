import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { StatusBadge } from "../components/StatusBadge";

describe("StatusBadge", () => {
  it("renders the status label", () => {
    render(<StatusBadge status="error" />);
    expect(screen.getByRole("status")).toHaveTextContent("error");
  });

  it("falls back for unknown statuses without crashing", () => {
    render(<StatusBadge status="weird" />);
    expect(screen.getByRole("status")).toHaveTextContent("weird");
  });
});
