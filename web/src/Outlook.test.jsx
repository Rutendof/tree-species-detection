import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Outlook from "./Outlook.jsx";

const data = {
  species: [
    { name: "Adansonia digitata", now: 0.8, in_2050: 0.4, verdict: "declining" },
    { name: "Colophospermum mopane", now: 0.7, in_2050: 0.7, verdict: "safe", reliability: "low" },
  ],
  note: "Guidance only.",
};

describe("Outlook", () => {
  it("renders_outlook_rows_from_api", () => {
    render(<Outlook data={data} />);
    expect(screen.getByText("Adansonia digitata")).toBeInTheDocument();
    expect(screen.getByText("Declining by 2050")).toBeInTheDocument();
    expect(screen.getByText("Safe bet")).toBeInTheDocument();
  });

  it("flags_low_confidence_species", () => {
    render(<Outlook data={data} />);
    expect(screen.getByText("Low confidence")).toBeInTheDocument();
  });

  it("shows_error_message_on_outside_coverage", () => {
    const err = Object.assign(new Error("x"), { code: "outside_coverage" });
    render(<Outlook error={err} />);
    expect(screen.getByRole("alert")).toHaveTextContent(/outside Southern Africa/i);
  });

  it("prompts_before_a_point_is_picked", () => {
    render(<Outlook />);
    expect(screen.getByText(/Click anywhere on the map/i)).toBeInTheDocument();
  });
});
