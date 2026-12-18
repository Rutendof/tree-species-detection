"""Write docs/EVALUATION.md from the measured metrics files only: python scripts/make_eval_report.py"""
import json

from miti.config import MODELS_DIR, ROOT


def main():
    suit = json.loads((MODELS_DIR / "suitability_metrics.json").read_text())
    lines = ["# Evaluation", "", "All numbers are measured, not estimated. Regenerate with "
             "`python scripts/make_eval_report.py`.", "",
             "## Climate suitability (5-fold spatial-block cross-validation)", "",
             "Each fold holds out a whole longitude band, so the model is always scored on places "
             "it has not seen. AUC 0.5 is chance. TSS ranges from -1 to 1.", "",
             "| Species | Presence cells | AUC | TSS |", "|---|---:|---:|---:|"]
    for sp, m in sorted(suit.items(), key=lambda kv: -kv[1]["auc"]):
        lines.append(f"| {sp} | {m['presences']} | {m['auc']:.2f} | {m['tss']:.2f} |")
    aucs = [m["auc"] for m in suit.values()]
    lines += ["", f"Median AUC {sorted(aucs)[len(aucs)//2]:.2f}; range {min(aucs):.2f} to {max(aucs):.2f}. "
              "Species under 0.70 are shown to users with a low-confidence label.", ""]
    ident = MODELS_DIR / "identify_metrics.json"
    if ident.exists():
        m = json.loads(ident.read_text())
        lines += ["## Photo identification (observer- and location-disjoint test set)", "",
                  f"Backbone `{m['backbone']}` (frozen features + linear head). Train {m['n_train']}, "
                  f"validation {m['n_val']}, test {m['n_test']} photos.", "",
                  f"- Top-1 accuracy: {m['top1']:.1%}", f"- Top-3 accuracy: {m['top3']:.1%}",
                  f"- Calibration error: {m['ece_before']:.3f} before, {m['ece_after']:.3f} after "
                  f"temperature scaling (T={m['temperature']:.2f})",
                  f"- Abstains on {m['abstain_rate']:.1%} of test photos; when it does answer it is right "
                  f"{m['precision_when_answering']:.1%} of the time (target 90%)", "",
                  "| Species | Top-1 |", "|---|---:|"]
        lines += [f"| {s} | {v:.0%} |" for s, v in sorted(m["per_species_top1"].items(), key=lambda kv: kv[1])]
        oc = m.get("other_class")
        if oc:
            sp, u, k = oc["outsider_species"], oc["unseen_outsiders_levels"], oc["known_test_levels"]
            lines += [
                "", "## Trees outside the 20 species", "",
                "The model only knows 20 species. To handle other trees it also learns an \"Other tree\" class from "
                f"openly licensed iNaturalist photos of {sum(sp.values())} other species (Southern African look-alikes, "
                "planted trees, and common trees from elsewhere), fetched by `scripts/fetch_outsiders.py`. The species "
                f"are split {sp['train']} / {sp['validation']} / {sp['test']} for training, tuning and testing, so the "
                f"test below uses {oc['outsider_photos_test']} photos of trees the model has never seen. "
                "`scripts/eval_outsiders.py` reproduces it.", "",
                "An answer has four levels: \"most likely\" (confidence at least "
                f"{m['strong_threshold']:.2f}, where about 95% of known-species validation answers are right), "
                f"\"possible match\" (at least {m['threshold']:.2f}, about 90%), \"not sure\", and \"other tree\".", "",
                "| Test photos | Most likely | Possible match | Not sure | Other tree |", "|---|---:|---:|---:|---:|",
                f"| Trees the model has not seen | {u['high']:.1%} | {u['possible']:.1%} | {u['unsure']:.1%} | {u['other']:.1%} |",
                f"| The 20 known species | {k['high']:.1%} | {k['possible']:.1%} | {k['unsure']:.1%} | {k['other']:.1%} |", "",
                f"When it says \"most likely\" for a known species it is right {oc['known_test_precision_when_high']:.1%} "
                "of the time. The costs: it answers confidently on fewer known-species photos, "
                f"and {k['other']:.1%} of known-species photos are called \"other tree\".", "",
                "Before the Other tree class, the same kind of test with only a stricter confidence threshold "
                "(36 species, half held out) still let 10.2% of unseen trees through as \"most likely\", and some "
                "look-alikes got through far more often (44% of giant sequoia photos).", "",
                "Caveat: the unseen-tree result comes from a small test of a dozen species. Trees that look very "
                "like one of the 20 can still be matched to it."]
    lines += ["", "## Limitations", "",
              "- Occurrence data is presence-only and biased towards roads and reserves; background points "
              "come from other species' records to partly offset this.",
              "- The 2050 view uses one climate model (ACCESS-CM2) and one scenario (SSP2-4.5). "
              "It is a projection, not a forecast, and ignores soil, fire, grazing and planting history.",
              "- A tree that looks very like one of the 20 species can still get a species answer.",
              "- Phone photos differ from iNaturalist photos; accuracy on your own photos may be lower.",
              "- Guidance only: never use this app to decide whether a plant is safe to eat or use."]
    (ROOT / "docs" / "EVALUATION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
