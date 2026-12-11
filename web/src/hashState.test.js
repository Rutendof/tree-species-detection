import { describe, expect, it } from "vitest";
import { buildHash, parseHash } from "./hashState.js";

describe("hashState", () => {
  it("round_trips_tab_tree_period_and_pin", () => {
    const s = { tab: "plant", focus: "Adansonia digitata", period: "2050", at: [29.5, -18.46] };
    expect(parseHash(buildHash(s))).toEqual(s);
  });
  it("omits_defaults_and_empty_values", () => {
    expect(buildHash({ tab: "identify", focus: null, period: "now", at: null })).toBe("");
  });
  it("ignores_junk_and_unknown_values", () => {
    expect(parseHash("#tab=hack&tree=<script>&period=3000&at=abc,def")).toEqual({ tab: "identify", focus: null, period: "now", at: null });
  });
  it("rejects_pins_outside_the_world", () => {
    expect(parseHash("#at=500,-18").at).toBeNull();
  });
});
