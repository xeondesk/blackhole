import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

import { GeneratePage } from "./GeneratePage";
import { errorResponse, jsonResponse } from "../test/fetchHelpers";
import { makeExtension, makeGenerateResponse } from "../test/factories";
import type { SourcesResponse } from "../api/types";

const sources: SourcesResponse = {
  sources: [],
  extensions: [makeExtension()],
};

function renderGenerate() {
  return render(
    <MemoryRouter>
      <GeneratePage />
    </MemoryRouter>,
  );
}

function fetchFor(
  responses: Record<
    string,
    (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>
  >,
) {
  return vi.fn(
    (input: RequestInfo | URL, init?: RequestInit) => {
      const path = String(input);
      const handler = responses[path];
      if (!handler) {
        return Promise.reject(new Error(`unexpected request: ${path}`));
      }
      return handler(input, init);
    },
  );
}

describe("GeneratePage", () => {
  it("validates the target IP before submitting", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      fetchFor({ "/api/sources": () => Promise.resolve(jsonResponse(sources)) }),
    );

    renderGenerate();

    const ipInput = await screen.findByLabelText(/Target IP address/i);
    await user.clear(ipInput);
    await user.click(screen.getByRole("button", { name: "Generate preview" }));

    expect(await screen.findByText("Enter a target IP address.")).toBeInTheDocument();
    expect(screen.queryByText("Generated preview")).toBeNull();
  });

  it("submits options, renders results, and exposes download links", async () => {
    const user = userEvent.setup();
    const generateResponse = makeGenerateResponse({
      rule_count: 145082,
      size_bytes: 4567890,
      extensions: ["social"],
    });
    const generateMock = vi.fn(() =>
      Promise.resolve(jsonResponse(generateResponse)),
    );
    vi.stubGlobal(
      "fetch",
      fetchFor({
        "/api/sources": () => Promise.resolve(jsonResponse(sources)),
        "/api/generate": generateMock,
      }),
    );

    renderGenerate();

    const ipInput = await screen.findByLabelText(/Target IP address/i);
    await user.clear(ipInput);
    await user.type(ipInput, "127.0.0.1");
    await user.click(screen.getByRole("checkbox", { name: /Social Extension/ }));
    await user.click(screen.getByRole("button", { name: "Generate preview" }));

    expect(await screen.findByText("Generated preview")).toBeInTheDocument();
    expect(screen.getByText("145,082")).toBeInTheDocument();
    expect(screen.getByText("4.36 MB")).toBeInTheDocument();
    const download = screen.getByRole("link", {
      name: /Download blackhole/,
    });
    expect(download).toHaveAttribute(
      "href",
      "/api/generate/token123/download",
    );

    await waitFor(() => {
      expect(generateMock).toHaveBeenCalledTimes(1);
      const [path, init] = generateMock.mock.calls[0] as unknown as [
        string,
        RequestInit,
      ];
      expect(path).toBe("/api/generate");
      expect(JSON.parse(String(init.body))).toEqual({
        target_ip: "127.0.0.1",
        extensions: ["social"],
        skip_static_blackhole: false,
        compress: false,
        minimise: false,
        nounifiedblackhole: false,
        keepdomaincomments: true,
      });
    });
  });

  it("renders API errors from generation failures", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      fetchFor({
        "/api/sources": () => Promise.resolve(jsonResponse(sources)),
        "/api/generate": () =>
          Promise.resolve(errorResponse(422, "Unknown extensions: nope")),
      }),
    );

    renderGenerate();

    await user.click(
      await screen.findByRole("button", { name: "Generate preview" }),
    );

    expect(await screen.findByText("Generation failed")).toBeInTheDocument();
    expect(screen.getByText("Unknown extensions: nope")).toBeInTheDocument();
  });

  it("unchecks compress when minimise is enabled, then submits minimise only", async () => {
    const user = userEvent.setup();
    const generateMock = vi.fn(() =>
      Promise.resolve(jsonResponse(makeGenerateResponse())),
    );
    vi.stubGlobal(
      "fetch",
      fetchFor({
        "/api/sources": () => Promise.resolve(jsonResponse(sources)),
        "/api/generate": generateMock,
      }),
    );

    renderGenerate();

    await user.click(screen.getByRole("checkbox", { name: /Compress output/ }));
    await user.click(screen.getByRole("checkbox", { name: /Minimise output/ }));

    expect(screen.getByRole("checkbox", { name: /Compress output/ })).not.toBeChecked();
    expect(screen.getByRole("checkbox", { name: /Minimise output/ })).toBeChecked();
    await user.click(screen.getByRole("button", { name: "Generate preview" }));

    expect(generateMock).toHaveBeenCalledTimes(1);
    const [path, init] = generateMock.mock.calls[0] as unknown as [
      string,
      RequestInit,
    ];
    expect(path).toBe("/api/generate");
    expect(JSON.parse(String(init.body))).toEqual({
      target_ip: "0.0.0.0",
      extensions: [],
      skip_static_blackhole: false,
      compress: false,
      minimise: true,
      nounifiedblackhole: false,
      keepdomaincomments: true,
    });
  });
});
