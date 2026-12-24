import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

import { HomePage } from "./HomePage";
import { errorResponse, jsonResponse } from "../test/fetchHelpers";
import type { StatsResponse } from "../api/types";

const stats: StatsResponse = {
  summary: {
    variants: 12,
    extensions: 8,
    base_sources: 60,
    extension_sources: 180,
    base_entries: 123456,
    largest_variant_id: "gambling-porn-social",
    largest_variant_entries: 210000,
    generated_at: "2026-01-01T00:00:00Z",
  },
  variants: [],
  history: [],
};

function renderHome() {
  return render(
    <MemoryRouter>
      <HomePage />
    </MemoryRouter>,
  );
}

describe("HomePage", () => {
  it("shows repository metrics once stats load", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(jsonResponse(stats))),
    );

    renderHome();

    expect(
      await screen.findByText("Pre-generated variants"),
    ).toBeInTheDocument();
    expect(screen.getByText("123,456")).toBeInTheDocument();
    expect(screen.getByText("210,000")).toBeInTheDocument();
    expect(
      screen.getByText("60 base · 180 extension · 8 categories"),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open generator →" })).toHaveAttribute(
      "href",
      "/generate",
    );
  });

  it("shows an error state when the stats request fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(errorResponse(500, "kaboom"))),
    );

    renderHome();

    expect(await screen.findByText("Could not load stats")).toBeInTheDocument();
    expect(screen.getByText("kaboom")).toBeInTheDocument();
  });
});
