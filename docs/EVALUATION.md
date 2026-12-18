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

- Top-1 accuracy: 66.2%
- Top-3 accuracy: 84.1%
- Calibration error: 0.040 before, 0.047 after temperature scaling (T=0.95)
- Abstains on 58.4% of test photos; when it does answer it is right 94.2% of the time (target 90%)

| Species | Top-1 |
|---|---:|
| Julbernardia globiflora | 23% |
| Brachystegia spiciformis | 33% |
| Combretum erythrophyllum | 36% |
| Faidherbia albida | 43% |
| Vachellia gerrardii | 43% |
| Burkea africana | 52% |
| Sclerocarya birrea | 56% |
| Vachellia karroo | 58% |
| Senegalia nigrescens | 59% |
| Combretum imberbe | 65% |
| Diospyros mespiliformis | 65% |
| Vachellia tortilis | 70% |
| Ficus sycomorus | 71% |
| Combretum apiculatum | 80% |
| Adansonia digitata | 81% |
| Kigelia africana | 82% |
| Terminalia sericea | 83% |
| Pterocarpus angolensis | 84% |
| Colophospermum mopane | 85% |
| Jacaranda mimosifolia | 85% |

## Trees outside the 20 species

The model only knows 20 species. To handle other trees it also learns an "Other tree" class from openly licensed iNaturalist photos of 79 other species (Southern African look-alikes, planted trees, and common trees from elsewhere), fetched by `scripts/fetch_outsiders.py`. The species are split 55 / 12 / 12 for training, tuning and testing, so the test below uses 300 photos of trees the model has never seen. `scripts/eval_outsiders.py` reproduces it.

An answer has four levels: "most likely" (confidence at least 0.85, where about 95% of known-species validation answers are right), "possible match" (at least 0.73, about 90%), "not sure", and "other tree".

| Test photos | Most likely | Possible match | Not sure | Other tree |
|---|---:|---:|---:|---:|
| Trees the model has not seen | 1.3% | 1.3% | 31.0% | 66.3% |
| The 20 known species | 29.6% | 12.0% | 51.0% | 7.4% |

When it says "most likely" for a known species it is right 99.1% of the time. The costs: it answers confidently on fewer known-species photos, and 7.4% of known-species photos are called "other tree".

Before the Other tree class, the same kind of test with only a stricter confidence threshold (36 species, half held out) still let 10.2% of unseen trees through as "most likely", and some look-alikes got through far more often (44% of giant sequoia photos).

Caveat: the unseen-tree result comes from a small test of a dozen species. Trees that look very like one of the 20 can still be matched to it.

## Limitations

- Occurrence data is presence-only and biased towards roads and reserves; background points come from other species' records to partly offset this.
- The 2050 view uses one climate model (ACCESS-CM2) and one scenario (SSP2-4.5). It is a projection, not a forecast, and ignores soil, fire, grazing and planting history.
- A tree that looks very like one of the 20 species can still get a species answer.
- Phone photos differ from iNaturalist photos; accuracy on your own photos may be lower.
- Guidance only: never use this app to decide whether a plant is safe to eat or use.
