import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { VariantsPage } from "./VariantsPage";
import { errorResponse, jsonResponse } from "../test/fetchHelpers";
import { makeVariant } from "../test/factories";
import type { VariantsResponse } from "../api/types";

const variants: VariantsResponse = {
  total: 2,
  variants: [
    makeVariant(),
    makeVariant({
      id: "social",
      extensions: ["social"],
      entries: 210000,
      size_bytes: 9000000,
      location: "alternates/social/",
      sources: [{ name: "Social Extension" } as never],
      has_readme: false,
    }),
  ],
};

describe("VariantsPage", () => {
  it("lists variants with counts, sizes, and downloads", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(jsonResponse(variants))),
    );

    render(<VariantsPage />);

    expect(await screen.findAllByText("base")).toHaveLength(2);
    expect(screen.getByText("123,456")).toBeInTheDocument();
    expect(screen.getByText("210,000")).toBeInTheDocument();
    expect(screen.getByText("4.36 MB")).toBeInTheDocument();
    expect(screen.getByText("alternates/social/")).toBeInTheDocument();
    const downloadLinks = screen.getAllByRole("link", { name: "Blackhole" });
    expect(downloadLinks).toHaveLength(2);
    downloadLinks.forEach((link) => {
      expect(link.getAttribute("href")).toBe("/api/variants/base/blackhole");
    });
    expect(screen.getByText("Showing 2 of 2 variants")).toBeInTheDocument();
  });

  it("filters and sorts variants", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(jsonResponse(variants))),
    );

    render(<VariantsPage />);

    const filter = await screen.findByLabelText(/Filter variants/i);
    await user.type(filter, "social");
    expect(await screen.findByText("Showing 1 of 2 variants")).toBeInTheDocument();
    expect(screen.queryByText("123,456")).toBeNull();

    await user.clear(filter);
    await user.click(screen.getByRole("button", { name: /Entries/ }));
    expect(screen.getByText("123,456")).toBeInTheDocument();
  });

  it("shows an error state with retry", async () => {
    let calls = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(() => {
        calls += 1;
        if (calls === 1) {
          return Promise.resolve(errorResponse(500, "backend down"));
        }
        return Promise.resolve(jsonResponse(variants));
      }),
    );

    render(<VariantsPage />);

    expect(await screen.findByText("Could not load variants")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("123,456")).toBeInTheDocument();
  });

  it("shows an empty state when no variants exist", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(jsonResponse({ variants: [], total: 0 }))),
    );

    render(<VariantsPage />);

    expect(
      await screen.findByText("No variants found"),
    ).toBeInTheDocument();
  });
});
