import { act, renderHook } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";
import useStored from "./useStored.js";

beforeEach(() => localStorage.clear());

describe("useStored", () => {
  it("persists_values_between_mounts", () => {
    const a = renderHook(() => useStored("k", []));
    act(() => a.result.current[1](["x"]));
    a.unmount();
    expect(renderHook(() => useStored("k", [])).result.current[0]).toEqual(["x"]);
  });
  it("survives_corrupt_storage", () => {
    localStorage.setItem("k", "{not json");
    expect(renderHook(() => useStored("k", ["fallback"])).result.current[0]).toEqual(["fallback"]);
  });
  it("accepts_updater_functions", () => {
    const h = renderHook(() => useStored("k", 1));
    act(() => h.result.current[1]((n) => n + 1));
    expect(h.result.current[0]).toBe(2);
  });
});
