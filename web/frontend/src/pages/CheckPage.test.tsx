import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

import { CheckPage } from "./CheckPage";
import { errorResponse, jsonResponse } from "../test/fetchHelpers";
import type { CheckResponse, SourcesResponse } from "../api/types";

const sources: SourcesResponse = {
  sources: [],
  extensions: [
    {
      id: "social",
      name: "Social Extension",
      description: "",
      source_ids: ["extensions/social"],
      last_updated: null,
    },
  ],
};

const checkResponse: CheckResponse = {
  results: [
    {
      query: "https://ALPHA.example.com/path",
      domain: "alpha.example.com",
      valid: true,
      error: null,
      blocked: true,
      blocked_by: ["base"],
      matches: [
        {
          source_id: "data/one",
          name: "Source One",
          kind: "base",
          extension: null,
        },
      ],
    },
    {
      query: "not a domain",
      domain: "",
      valid: false,
      error: "Invalid domain",
      blocked: false,
      blocked_by: [],
      matches: [],
    },
  ],
  selected_extensions: ["social"],
  variant: "social",
  total_checked: 2,
  total_blocked: 1,
};

function fetchFor(responses: Record<string, () => Promise<Response>>) {
  return vi.fn((input: RequestInfo | URL) => {
    const path = String(input);
    const handler = responses[path];
    if (!handler) {
      return Promise.reject(new Error(`unexpected request: ${path}`));
    }
    return handler();
  });
}

function renderCheck() {
  return render(
    <MemoryRouter>
      <CheckPage />
    </MemoryRouter>,
  );
}

describe("CheckPage", () => {
  it("requires at least one domain", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      fetchFor({ "/api/sources": () => Promise.resolve(jsonResponse(sources)) }),
    );

    renderCheck();

    await user.click(await screen.findByRole("button", { name: "Check domains" }));

    expect(
      await screen.findByText("Enter at least one domain to check."),
    ).toBeInTheDocument();
  });

  it("renders per-domain results with matches and status badges", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      fetchFor({
        "/api/sources": () => Promise.resolve(jsonResponse(sources)),
        "/api/check": () => Promise.resolve(jsonResponse(checkResponse)),
      }),
    );

    renderCheck();

    const textarea = await screen.findByLabelText(
      /Domains, URLs, or hostnames/i,
    );
    await user.type(textarea, "https://ALPHA.example.com/path not a domain");
    await user.click(screen.getByRole("checkbox", { name: /Social Extension/ }));
    await user.click(screen.getByRole("button", { name: "Check domains" }));

    expect(await screen.findByText("variant: social")).toBeInTheDocument();
    expect(screen.getByText("alpha.example.com")).toBeInTheDocument();
    expect(screen.getByText("Query: https://ALPHA.example.com/path")).toBeInTheDocument();
    expect(screen.getAllByText("Blocked").length).toBeGreaterThan(0);
    expect(screen.getByText("Invalid")).toBeInTheDocument();
    expect(screen.getByText("Source One")).toBeInTheDocument();
  });

  it("renders API errors from check failures", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      fetchFor({
        "/api/sources": () => Promise.resolve(jsonResponse(sources)),
        "/api/check": () =>
          Promise.resolve(errorResponse(422, "At most 2 domains can be checked")),
      }),
    );

    renderCheck();

    const textarea = await screen.findByLabelText(
      /Domains, URLs, or hostnames/i,
    );
    await user.type(textarea, "a.example.com");
    await user.click(screen.getByRole("button", { name: "Check domains" }));

    expect(await screen.findByText("Check failed")).toBeInTheDocument();
    expect(
      screen.getByText("At most 2 domains can be checked"),
    ).toBeInTheDocument();
  });
});
