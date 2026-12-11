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
    lines += ["", "## Limitations", "",
              "- Occurrence data is presence-only and biased towards roads and reserves; background points "
              "come from other species' records to partly offset this.",
              "- The 2050 view uses one climate model (ACCESS-CM2) and one scenario (SSP2-4.5). "
              "It is a projection, not a forecast, and ignores soil, fire, grazing and planting history.",
              "- Phone photos differ from iNaturalist photos; accuracy on your own photos may be lower.",
              "- Guidance only: never use this app to decide whether a plant is safe to eat or use."]
    (ROOT / "docs" / "EVALUATION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
