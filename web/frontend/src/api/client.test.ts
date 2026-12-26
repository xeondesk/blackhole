import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, api, errorMessage } from "./client";
import { errorResponse, jsonResponse } from "../test/fetchHelpers";
import type { GenerateRequest } from "./types";

const validRequest: GenerateRequest = {
  target_ip: "0.0.0.0",
  extensions: ["social"],
  skip_static_blackhole: false,
  compress: false,
  minimise: false,
  nounifiedblackhole: false,
  keepdomaincomments: true,
};

describe("api client", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("returns parsed JSON for successful GET requests", async () => {
    const fetchMock = vi.fn(() =>
      Promise.resolve(jsonResponse({ status: "ok", version: "1", repo_ready: true })),
    );
    vi.stubGlobal("fetch", fetchMock);

    const health = await api.getHealth();
    expect(health.status).toBe("ok");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/health",
      expect.objectContaining({ headers: expect.anything() }),
    );
  });

  it("sends JSON bodies for POST requests", async () => {
    const fetchMock = vi.fn(() => Promise.resolve(jsonResponse({})));
    vi.stubGlobal("fetch", fetchMock);

    await api.generate(validRequest);
    const [path, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(path).toBe("/api/generate");
    expect(init.method).toBe("POST");
    expect(String(init.body)).toBe(JSON.stringify(validRequest));
  });

  it("surfaces detail strings from error responses", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(errorResponse(422, "Unknown extensions: nope"))),
    );

    await expect(api.generate(validRequest)).rejects.toMatchObject({
      status: 422,
      detail: "Unknown extensions: nope",
    });
  });

  it("formats pydantic validation arrays into readable messages", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve(
          errorResponse(422, [
            {
              type: "value_error",
              loc: ["body", "target_ip"],
              msg: "target_ip must be a valid IPv4 or IPv6 address",
            },
          ]),
        ),
      ),
    );

    await expect(api.generate(validRequest)).rejects.toMatchObject({
      status: 422,
      detail: "target_ip: target_ip must be a valid IPv4 or IPv6 address",
    });
  });

  it("reports network failures as ApiError with status 0", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.reject(new TypeError("Failed to fetch"))),
    );

    const error = await api.getStats().catch((err) => err);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBe(0);
    expect(error.detail).toContain("Unable to reach the API");
  });

  it("falls back to a status message when detail is missing", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve(
          new Response("Not Found", { status: 404, headers: { "Content-Type": "text/plain" } }),
        ),
      ),
    );

    await expect(api.getSources()).rejects.toMatchObject({
      status: 404,
      detail: "Request failed with status 404",
    });
  });

  it("maps unknown errors to friendly messages", () => {
    expect(errorMessage(new ApiError(500, "boom"))).toBe("boom");
    expect(errorMessage(new Error("nope"))).toBe("nope");
    expect(errorMessage("weird")).toContain("Something went wrong");
  });
});
