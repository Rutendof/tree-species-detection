import { afterEach, describe, expect, it, vi } from "vitest";
import { getOutlook } from "./api.js";

afterEach(() => vi.unstubAllGlobals());

describe("api errors", () => {
  it("turns_a_validation_error_list_into_readable_text", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: false,
      status: 422,
      json: async () => ({ detail: [{ loc: ["query", "lon"], msg: "Input should be less than or equal to 180" }] }),
    }));
    await expect(getOutlook(999, 0)).rejects.toThrow(/less than or equal to 180/);
    await expect(getOutlook(999, 0)).rejects.not.toThrow(/object Object/);
  });
});
