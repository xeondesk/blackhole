import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ExtensionCheckboxes } from "./ExtensionCheckboxes";
import { makeExtension } from "../test/factories";

const extensions = [
  makeExtension(),
  makeExtension({
    id: "gambling",
    name: "Gambling Extension",
    description: "Gambling sources",
  }),
];

describe("ExtensionCheckboxes", () => {
  it("toggles selection and keeps it sorted", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    const { rerender } = render(
      <ExtensionCheckboxes extensions={extensions} selected={[]} onChange={onChange} />,
    );

    await user.click(screen.getByRole("checkbox", { name: /Gambling/ }));
    expect(onChange).toHaveBeenLastCalledWith(["gambling"]);

    rerender(
      <ExtensionCheckboxes
        extensions={extensions}
        selected={["gambling"]}
        onChange={onChange}
      />,
    );

    await user.click(
      screen.getByRole("checkbox", { name: /Social Extension/ }),
    );
    expect(onChange).toHaveBeenLastCalledWith(["gambling", "social"]);
  });

  it("deselects a previously selected extension", async () => {
    const user = userEvent.setup();
    const onChange = vi.fn();
    render(
      <ExtensionCheckboxes
        extensions={extensions}
        selected={["social", "gambling"]}
        onChange={onChange}
      />,
    );

    await user.click(screen.getByRole("checkbox", { name: /Social Extension/ }));
    expect(onChange).toHaveBeenLastCalledWith(["gambling"]);
  });

  it("shows an empty hint when no extensions exist", () => {
    render(
      <ExtensionCheckboxes extensions={[]} selected={[]} onChange={vi.fn()} />,
    );
    expect(
      screen.getByText("No extensions are available in this deployment."),
    ).toBeInTheDocument();
  });
});
