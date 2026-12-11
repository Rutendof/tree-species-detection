import { act, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("./api.js", () => ({ getOutlook: vi.fn() }));
import { getOutlook } from "./api.js";
import useOutlook from "./useOutlook.js";

const deferred = () => {
  let resolve;
  const promise = new Promise((r) => { resolve = r; });
  return { promise, resolve };
};

describe("useOutlook", () => {
  it("ignores_a_slower_response_from_an_earlier_click", async () => {
    const slow = deferred();
    const fast = deferred();
    getOutlook.mockReturnValueOnce(slow.promise).mockReturnValueOnce(fast.promise);
    const { result } = renderHook(() => useOutlook());

    let first, second;
    act(() => { first = result.current.pick(31.05, -17.83); });   // Harare, slow
    act(() => { second = result.current.pick(18.42, -33.92); });  // Cape Town, fast
    await act(async () => { fast.resolve({ species: [{ name: "Cape" }] }); await second; });
    await act(async () => { slow.resolve({ species: [{ name: "Harare" }] }); await first; });

    expect(result.current.state.data.species[0].name).toBe("Cape");
    expect(result.current.state.at[1]).toBeCloseTo(-33.92);
  });

  it("surfaces_errors_for_the_latest_click", async () => {
    getOutlook.mockRejectedValueOnce(Object.assign(new Error("x"), { code: "outside_coverage" }));
    const { result } = renderHook(() => useOutlook());
    await act(async () => { await result.current.pick(5, 5); });
    expect(result.current.state.error.code).toBe("outside_coverage");
  });
});
