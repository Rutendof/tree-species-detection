import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { rangeToGeoJSON } from "./Map.jsx";
import SpeciesView from "./SpeciesView.jsx";

vi.mock("maplibre-gl", () => ({ default: {} }));
vi.mock("maplibre-gl/dist/maplibre-gl.css", () => ({}));

const outlook = { species: [{ name: "Adansonia digitata", now: 0.8, in_2050: 0.4, verdict: "declining" }] };

describe("SpeciesView", () => {
  it("credits_the_photographer_and_licence", () => {
    render(<SpeciesView name="Adansonia digitata" onBack={() => {}} onPeriod={() => {}} period="now" />);
    expect(screen.getByText(/Photo:/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /CC/ })).toHaveAttribute("href", expect.stringContaining("creativecommons"));
  });

  it("shows_how_the_tree_fares_at_the_pinned_spot", () => {
    render(<SpeciesView name="Adansonia digitata" outlook={outlook} onBack={() => {}} onPeriod={() => {}} period="now" />);
    expect(screen.getByText("Declining by 2050")).toBeInTheDocument();
    expect(screen.getByText(/80% now → 40% in 2050/)).toBeInTheDocument();
  });

  it("switches_period_and_goes_back", () => {
    const onPeriod = vi.fn(), onBack = vi.fn();
    render(<SpeciesView name="Adansonia digitata" onBack={onBack} onPeriod={onPeriod} period="now" />);
    fireEvent.click(screen.getByRole("button", { name: "2050" }));
    fireEvent.click(screen.getByRole("button", { name: /Back/ }));
    expect(onPeriod).toHaveBeenCalledWith("2050");
    expect(onBack).toHaveBeenCalled();
  });

  it("falls_back_to_an_unknown_species_without_crashing", () => {
    render(<SpeciesView name="Mystery tree" onBack={() => {}} onPeriod={() => {}} period="now" />);
    expect(screen.getByText("Mystery tree", { selector: "p" })).toBeInTheDocument();
  });
});

describe("SpeciesView full photo", () => {
  it("opens_the_whole_photo_and_closes_on_escape", () => {
    render(<SpeciesView name="Adansonia digitata" onBack={() => {}} onPeriod={() => {}} period="now" />);
    fireEvent.click(screen.getByRole("button", { name: /View the full photo/ }));
    expect(screen.getByRole("dialog", { name: "Full photo" })).toBeInTheDocument();
    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("leads_with_the_whole_tree_photo", () => {
    render(<SpeciesView name="Adansonia digitata" onBack={() => {}} onPeriod={() => {}} period="now" />);
    expect(screen.getByText(/Whole tree · tap to enlarge/)).toBeInTheDocument();
  });
});

describe("rangeToGeoJSON", () => {
  it("makes_a_square_per_cell_carrying_both_periods", () => {
    const g = rangeToGeoJSON({ step: 1, cells: [[30, -20, 0.9, 0.4]] });
    expect(g.features).toHaveLength(1);
    expect(g.features[0].properties).toEqual({ now: 0.9, "2050": 0.4 });
    expect(g.features[0].geometry.coordinates[0][0]).toEqual([29.5, -20.5]);
  });
  it("handles_no_range", () => expect(rangeToGeoJSON(null).features).toEqual([]));
});
