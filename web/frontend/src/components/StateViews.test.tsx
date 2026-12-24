import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { EmptyState, ErrorState, LoadingState } from "./StateViews";

describe("StateViews", () => {
  it("renders a loading state with status semantics", () => {
    render(<LoadingState label="Loading variants…" />);
    const status = screen.getByRole("status");
    expect(status).toHaveTextContent("Loading variants…");
  });

  it("renders an error state with retry", async () => {
    const onRetry = vi.fn();
    render(<ErrorState message="boom" onRetry={onRetry} />);
    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Something went wrong");
    expect(alert).toHaveTextContent("boom");
    const button = screen.getByRole("button", { name: "Try again" });
    button.click();
    expect(onRetry).toHaveBeenCalledOnce();
  });

  it("renders an empty state without retry button", () => {
    render(<EmptyState title="No variants found" description="Try again." />);
    expect(screen.getByText("No variants found")).toBeInTheDocument();
    expect(screen.queryByRole("button")).toBeNull();
  });
});
