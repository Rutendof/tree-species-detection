import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Guide, { matches } from "./Guide.jsx";

describe("Guide", () => {
  it("lists_all_twenty_trees", () => {
    render(<Guide onOpen={() => {}} />);
    expect(screen.getAllByRole("button")).toHaveLength(20);
  });
  it("searches_by_common_or_scientific_name", () => {
    render(<Guide onOpen={() => {}} />);
    fireEvent.change(screen.getByLabelText("Search trees"), { target: { value: "adansonia" } });
    expect(screen.getAllByRole("button")).toHaveLength(1);
    expect(screen.getByText("Baobab")).toBeInTheDocument();
  });
  it("says_so_when_nothing_matches", () => {
    render(<Guide onOpen={() => {}} />);
    fireEvent.change(screen.getByLabelText("Search trees"), { target: { value: "zzz" } });
    expect(screen.getByText(/No tree matches/)).toBeInTheDocument();
  });
  it("narrows_to_trees_that_suit_the_pin_in_2050", () => {
    const outlook = { species: [{ name: "Adansonia digitata", now: 0.8, in_2050: 0.7 }, { name: "Kigelia africana", now: 0.8, in_2050: 0.2 }] };
    render(<Guide onOpen={() => {}} outlook={outlook} />);
    fireEvent.click(screen.getByLabelText(/Only trees that suit/));
    expect(screen.getAllByRole("button")).toHaveLength(1);
  });
  it("matches_helper_ignores_case_and_spaces", () => expect(matches({ common: "Baobab", name: "x" }, "  BAO ")).toBe(true));
});
