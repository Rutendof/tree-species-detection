import { describe, expect, it } from "vitest";
import { prepareForUpload } from "./prepare.js";

describe("prepareForUpload", () => {
  it("passes_a_small_allowed_photo_through_when_the_browser_cannot_decode_it", async () => {
    const f = new File(["x"], "a.png", { type: "image/png" });
    expect(await prepareForUpload(f)).toBe(f);
  });
  it("rejects_an_unreadable_format_with_a_plain_message", async () => {
    const f = new File(["x"], "a.heic", { type: "image/heic" });
    await expect(prepareForUpload(f)).rejects.toThrow(/choose a JPEG or PNG/);
  });
  it("rejects_an_undecodable_photo_too_big_to_send", async () => {
    const f = new File(["x"], "a.jpg", { type: "image/jpeg" });
    Object.defineProperty(f, "size", { value: 6 * 1024 * 1024 });
    await expect(prepareForUpload(f)).rejects.toThrow();
  });
});
