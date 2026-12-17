# Evaluation

All numbers are measured, not estimated. Regenerate with `python scripts/make_eval_report.py`.

## Climate suitability (5-fold spatial-block cross-validation)

Each fold holds out a whole longitude band, so the model is always scored on places it has not seen. AUC 0.5 is chance. TSS ranges from -1 to 1.

| Species | Presence cells | AUC | TSS |
|---|---:|---:|---:|
| Vachellia karroo | 658 | 0.95 | 0.74 |
| Combretum erythrophyllum | 310 | 0.86 | 0.54 |
| Brachystegia spiciformis | 317 | 0.83 | 0.53 |
| Julbernardia globiflora | 205 | 0.81 | 0.25 |
| Jacaranda mimosifolia | 829 | 0.80 | 0.43 |
| Pterocarpus angolensis | 491 | 0.80 | 0.41 |
| Colophospermum mopane | 863 | 0.78 | 0.36 |
| Sclerocarya birrea | 848 | 0.78 | 0.42 |
| Diospyros mespiliformis | 362 | 0.77 | 0.21 |
| Adansonia digitata | 789 | 0.75 | 0.33 |
| Burkea africana | 415 | 0.75 | 0.31 |
| Terminalia sericea | 1043 | 0.75 | 0.32 |
| Combretum imberbe | 575 | 0.74 | 0.26 |
| Vachellia tortilis | 782 | 0.73 | 0.34 |
| Senegalia nigrescens | 526 | 0.72 | 0.33 |
| Kigelia africana | 639 | 0.70 | 0.30 |
| Vachellia gerrardii | 177 | 0.70 | 0.22 |
| Ficus sycomorus | 495 | 0.69 | 0.25 |
| Combretum apiculatum | 604 | 0.66 | 0.19 |
| Faidherbia albida | 299 | 0.62 | 0.01 |

Median AUC 0.75; range 0.62 to 0.95. Species under 0.70 are shown to users with a low-confidence label.

## Photo identification (observer- and location-disjoint test set)

Backbone `vit_small_patch14_dinov2.lvd142m` (frozen features + linear head). Train 2422, validation 724, test 786 photos.

- Top-1 accuracy: 70.0%
- Top-3 accuracy: 86.9%
- Calibration error: 0.050 before, 0.033 after temperature scaling (T=0.94)
- Abstains on 48.7% of test photos; when it does answer it is right 91.1% of the time (target 90%)

| Species | Top-1 |
|---|---:|
| Combretum erythrophyllum | 38% |
| Julbernardia globiflora | 38% |
| Faidherbia albida | 43% |
| Vachellia gerrardii | 43% |
| Brachystegia spiciformis | 54% |
| Vachellia karroo | 58% |
| Senegalia nigrescens | 59% |
| Burkea africana | 60% |
| Sclerocarya birrea | 61% |
| Combretum imberbe | 68% |
| Diospyros mespiliformis | 72% |
| Vachellia tortilis | 73% |
| Ficus sycomorus | 77% |
| Adansonia digitata | 81% |
| Terminalia sericea | 83% |
| Combretum apiculatum | 83% |
| Colophospermum mopane | 85% |
| Pterocarpus angolensis | 86% |
| Kigelia africana | 87% |
| Jacaranda mimosifolia | 88% |

## Trees outside the 20 species

The model only knows 20 species, so a photo of any other tree is matched to the closest one. To measure how often
"not sure" catches that, `scripts/fetch_outsiders.py` downloads 900 openly licensed iNaturalist photos of 36 other
trees (sequoia, oak, pine, eucalyptus, maple, mango, coconut and others, 25 each) and `scripts/eval_outsiders.py`
runs them through the model. The species are split in two: half tuned the threshold, half only checked it.

The answer has three levels. "Most likely" needs a confidence of at least 0.851 (`strong_threshold`, chosen so
about 5% of the tuning-half outsiders reach it). Between 0.679 and 0.851 it is a "possible match" with a warning.
Below 0.679 it is "not sure".

| Threshold | Known-species test photos answered | Precision when answered | Outsiders answered (tuning half) | Outsiders answered (held-out half) |
|---|---:|---:|---:|---:|
| 0.679 (before) | 51.3% | 91.1% | 18.2% | 26.4% |
| 0.851 (now, "most likely") | 34.0% | 97.0% | 4.7% | 10.2% |

Another 17.3% of known-species photos land in "possible match", and 79.4% of those are right. Of all 900 outsider
photos, 7.4% reach "most likely", 14.9% "possible match" and 77.7% "not sure".

Some trees still get through: 44% of giant sequoia photos and 36% of royal poinciana photos reach "most likely",
because they look like species the model knows. Max-probability, margin and entropy were about equally good at
separating known from unknown trees (AUROC 0.69 to 0.70), so a stricter threshold is a trade, not a fix. The full
fix is an "other tree" class trained on photos like these.

## Limitations

- Occurrence data is presence-only and biased towards roads and reserves; background points come from other species' records to partly offset this.
- The 2050 view uses one climate model (ACCESS-CM2) and one scenario (SSP2-4.5). It is a projection, not a forecast, and ignores soil, fire, grazing and planting history.
- Trees outside the 20 species can still be answered confidently (see above).
- Phone photos differ from iNaturalist photos; accuracy on your own photos may be lower.
- Guidance only: never use this app to decide whether a plant is safe to eat or use.
