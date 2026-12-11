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

- Top-1 accuracy: 69.0%
- Top-3 accuracy: 86.0%
- Calibration error: 0.101 before, 0.041 after temperature scaling (T=0.82)
- Abstains on 51.4% of test photos; when it does answer it is right 91.6% of the time (target 90%)

| Species | Top-1 |
|---|---:|
| Faidherbia albida | 38% |
| Combretum erythrophyllum | 38% |
| Julbernardia globiflora | 38% |
| Vachellia gerrardii | 43% |
| Burkea africana | 47% |
| Brachystegia spiciformis | 50% |
| Vachellia karroo | 58% |
| Sclerocarya birrea | 61% |
| Senegalia nigrescens | 62% |
| Combretum imberbe | 65% |
| Diospyros mespiliformis | 74% |
| Vachellia tortilis | 76% |
| Ficus sycomorus | 81% |
| Terminalia sericea | 81% |
| Adansonia digitata | 83% |
| Pterocarpus angolensis | 84% |
| Combretum apiculatum | 84% |
| Colophospermum mopane | 85% |
| Kigelia africana | 87% |
| Jacaranda mimosifolia | 88% |

## Limitations

- Occurrence data is presence-only and biased towards roads and reserves; background points come from other species' records to partly offset this.
- The 2050 view uses one climate model (ACCESS-CM2) and one scenario (SSP2-4.5). It is a projection, not a forecast, and ignores soil, fire, grazing and planting history.
- Phone photos differ from iNaturalist photos; accuracy on your own photos may be lower.
- Guidance only: never use this app to decide whether a plant is safe to eat or use.
