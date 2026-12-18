import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Identify from "./Identify.jsx";

afterEach(() => vi.restoreAllMocks());

function upload() {
  const input = document.querySelector("input[type=file]");
  fireEvent.change(input, { target: { files: [new File(["x"], "a.png", { type: "image/png" })] } });
}

describe("Identify", () => {
  it("shows_not_sure_state_when_abstain", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ abstain: true, reason: "not sure: unclear.", top: [{ name: "Adansonia digitata", confidence: 0.4 }] }),
    }));
    render(<Identify />);
    upload();
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(/Not sure/));
    expect(screen.queryByText(/Most likely/)).toBeNull();
  });

  it("shows_the_species_when_confident", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ abstain: false, reason: null, top: [{ name: "Kigelia africana", confidence: 0.93 }] }),
    }));
    render(<Identify />);
    upload();
    await waitFor(() => expect(screen.getByText(/Most likely/)).toBeInTheDocument());
  });

  it("shows_server_error_message", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 415, json: async () => ({ detail: "the file is not a valid image" }) }));
    render(<Identify />);
    upload();
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(/not a valid image/));
  });
});

describe("Identify photos", () => {
  it("shows_the_reference_photo_and_opens_the_species", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ abstain: false, reason: null, top: [{ name: "Kigelia africana", confidence: 0.93 }], note: "n" }),
    }));
    const onOpen = vi.fn();
    render(<Identify onOpen={onOpen} />);
    upload();
    await waitFor(() => expect(screen.getByText(/Most likely/)).toBeInTheDocument());
    expect(screen.getByText("Your photo")).toBeInTheDocument();
    expect(screen.getAllByAltText("Sausage tree").length).toBeGreaterThan(0);
    fireEvent.click(screen.getByRole("button", { name: /See where Sausage tree grows/ }));
    expect(onOpen).toHaveBeenCalledWith("Kigelia africana");
  });
});

describe("Identify examples", () => {
  it("lets_you_try_an_example_without_a_photo", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ blob: async () => new Blob(["x"], { type: "image/jpeg" }) }) // the example photo
      .mockResolvedValueOnce({ ok: true, json: async () => ({ abstain: false, reason: null, top: [{ name: "Adansonia digitata", confidence: 0.9 }], note: "n" }) });
    vi.stubGlobal("fetch", fetchMock);
    render(<Identify />);
    fireEvent.click(screen.getByRole("button", { name: "Baobab" }));
    await waitFor(() => expect(screen.getByText(/Most likely/)).toBeInTheDocument());
    expect(fetchMock.mock.calls[1][0]).toMatch(/\/identify$/);
  });
});

describe("Identify size check", () => {
  it("refuses_an_absurdly_large_photo_without_uploading_it", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<Identify />);
    const big = new File(["x"], "big.jpg", { type: "image/jpeg" });
    Object.defineProperty(big, "size", { value: 41 * 1024 * 1024 });
    fireEvent.change(document.querySelector("input[type=file]"), { target: { files: [big] } });
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent(/too large to read/));
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("Identify capture", () => {
  it("offers_a_camera_input_and_a_gallery_input", () => {
    render(<Identify />);
    const inputs = [...document.querySelectorAll("input[type=file]")];
    expect(inputs).toHaveLength(2);
    expect(inputs.filter((i) => i.getAttribute("capture") === "environment")).toHaveLength(1);
    expect(inputs.every((i) => i.accept === "image/*")).toBe(true);
  });
});

describe("Identify possible match", () => {
  it("hedges_a_middle_confidence_answer_and_does_not_offer_to_save_it", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ abstain: false, level: "possible", reason: "Only a possible match.", top: [{ name: "Ficus sycomorus", confidence: 0.7 }] }),
    }));
    render(<Identify onSave={() => {}} />);
    fireEvent.change(document.querySelector("input[type=file]"), { target: { files: [new File(["x"], "a.png", { type: "image/png" })] } });
    await waitFor(() => expect(screen.getByText(/Possible match/)).toBeInTheDocument());
    expect(screen.queryByText(/Most likely/)).toBeNull();
    expect(screen.getByRole("status")).toHaveTextContent(/only knows 20/);
    expect(screen.queryByText(/Save to my journal/)).toBeNull();
  });
});

describe("Identify other tree", () => {
  it("says_the_tree_is_not_one_it_knows_and_does_not_claim_a_species", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ abstain: true, level: "other", reason: "outside", top: [{ name: "Ficus sycomorus", confidence: 0.08 }] }),
    }));
    render(<Identify onSave={() => {}} />);
    fireEvent.change(document.querySelector("input[type=file]"), { target: { files: [new File(["x"], "a.png", { type: "image/png" })] } });
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(/does not know/));
    expect(screen.queryByText(/Most likely|Possible match/)).toBeNull();
    expect(screen.queryByText(/Save to my journal/)).toBeNull();
  });
});
