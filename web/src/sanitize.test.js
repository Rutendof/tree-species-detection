import { describe, expect, it } from "vitest";
import { cleanFavourites, cleanJournal } from "./sanitize.js";

const good = { id: 1, name: "Adansonia digitata", confidence: 0.9, thumb: "data:image/jpeg;base64,/9j/4AAQ", date: "2026-12-11T10:00:00.000Z", at: [30, -18] };

describe("sanitize (localStorage is untrusted input)", () => {
  it("keeps_a_valid_journal_entry", () => expect(cleanJournal([good])).toEqual([good]));
  it("drops_non_arrays_and_junk", () => {
    expect(cleanJournal("x")).toEqual([]);
    expect(cleanJournal([null, 5, "a", {}])).toEqual([]);
  });
  it("drops_entries_naming_unknown_trees", () => expect(cleanJournal([{ ...good, name: "<img src=x onerror=alert(1)>" }])).toEqual([]));
  it("rejects_thumbnails_that_are_not_jpeg_data_urls", () => {
    for (const thumb of ["javascript:alert(1)", "https://evil.example/x.jpg", "data:text/html;base64,PHNjcmlwdD4=", "data:image/svg+xml;base64,PHN2Zz4="]) {
      expect(cleanJournal([{ ...good, thumb }])[0].thumb).toBeNull();
    }
  });
  it("clamps_confidence_and_validates_the_pin", () => {
    const e = cleanJournal([{ ...good, confidence: 99, at: [999, 5] }])[0];
    expect(e.confidence).toBe(1);
    expect(e.at).toBeNull();
  });
  it("caps_the_journal_length", () => expect(cleanJournal(Array.from({ length: 500 }, (_, i) => ({ ...good, id: i })))).toHaveLength(30));
  it("favourites_keep_only_known_unique_trees", () => {
    expect(cleanFavourites(["Adansonia digitata", "Adansonia digitata", "<script>", 5])).toEqual(["Adansonia digitata"]);
  });
});
