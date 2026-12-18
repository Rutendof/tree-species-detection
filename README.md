# Tree Species Detection

*Which tree is it, and which trees will still thrive here in 2050?*

[Live demo](https://tree-species-detection.vercel.app) · [Case study](https://rutendo-simango-portfolio.vercel.app/case-study/18) · [Evaluation](docs/EVALUATION.md)

## The problem

Planting a tree in Southern Africa is a decision that lasts decades, and the climate it was
chosen for will not be the climate it grows in. Someone planting a farm boundary, a school
orchard or a restoration plot has two practical questions and no easy way to answer either:

1. **Which species suits this exact spot, today and in 2050?** Range maps are coarse, and most
   tools ignore projected climate.
2. **What is this tree I am looking at?** Field guides assume you already know the family.

This app answers both for 20 Southern African trees, and it is built to say "not sure" instead of
guessing, because a confident wrong answer is worse than none.

> Guidance only, not expert advice. Never decide whether a plant is safe to eat or use from this app.

## What it does

| Identify from a photo | Plant for 2050 |
|---|---|
| ![Identify tab: a Baobab photo returns the species, a confidence and the top three](docs/images/identify.webp) | ![Climate suitability map for Baobab with today and 2050 views](docs/images/outlook.webp) |
| Upload or take a photo. It returns the species, a calibrated confidence and the top three. | Click the map. It ranks the 20 species by climate suitability, today and under projected 2050 climate. |

When the photo is a tree the app does not know, it says so instead of forcing one of the 20:

<img src="docs/images/other-tree.png" alt="Phone screen: the app says this looks like a tree it does not know" width="280">

An answer has four levels: **most likely**, **possible match** (with a warning), **not sure**, and
**other tree**. Each species in the outlook gets a verdict: a safe bet, declining, emerging or a
poor fit, and species with weaker maps are labelled low confidence.

## Architecture

```mermaid
flowchart LR
    subgraph Data["Open data (build time)"]
        G[GBIF sightings]
        I[iNaturalist photos<br/>CC licensed]
        W[WorldClim 2.1<br/>now and 2041-2060]
    end
    subgraph Train["Training (offline)"]
        S[20 gradient-boosted<br/>suitability models]
        D[DINOv2 features +<br/>linear head, 21 classes]
    end
    subgraph API["FastAPI"]
        ID["/identify"]
        OL["/outlook /suitability /range"]
    end
    UI[React + MapLibre app]
    G --> S
    W --> S
    I --> D
    S --> OL
    D --> ID
    UI -- photo, resized to 1600 px --> ID
    UI -- click on map --> OL
    ID -- level + top 3 --> UI
    OL -- ranked species, verdicts --> UI
```

The identifier is a frozen DINOv2 backbone with a temperature-scaled linear head, exported to ONNX.
The head has 21 classes: the 20 species plus "Other tree", learned from photos of 79 other species.
Suitability is one gradient-boosted model per species, trained on presence against target-group
background over 7 climate variables, one record per ~9 km cell, and scored with spatial-block
cross-validation.

## Sample data

Real responses from the live API.

`POST /identify` with the Baobab example photo:

```json
{"abstain": false, "level": "high",
 "top": [{"name": "Adansonia digitata", "confidence": 0.9995}, "..."]}
```

`/outlook` for Harare (lon 31.05, lat -17.8), first three species:

| Species | Suitability now | In 2050 | Verdict | Reliability |
|---|---:|---:|---|---|
| Brachystegia spiciformis | 0.935 | 0.668 | declining | good |
| Julbernardia globiflora | 0.910 | 0.782 | safe | good |
| Pterocarpus angolensis | 0.750 | 0.596 | declining | moderate |

## Results

Measured on photos from observers and places never seen in training. Full tables in
[docs/EVALUATION.md](docs/EVALUATION.md), reproducible with `python scripts/make_eval_report.py`.

| | |
|---|---|
| Climate suitability, median AUC (5-fold spatial-block CV) | 0.75 (range 0.62 to 0.95) |
| Photo identification, top-1 / top-3 on 786 test photos | 66.2% / 84.1% |
| When it answers "most likely" on a known species | right 99.1% of the time |
| Trees it has never seen (300 photos, 12 species) called "other tree" | 66.3% |
| Trees it has never seen answered "most likely" | 1.3% |

The costs, stated plainly: it answers confidently on only 29.6% of known-species photos, 7.4% of
known-species photos are called "other tree", and calibration error rose slightly (0.040 to 0.047).
Trees that look very like one of the 20 can still be matched to it.

## Engineering notes

- **Honest uncertainty.** The confidence cut-offs are chosen on validation data for about 90% and
  95% precision, not picked by eye. Upload validation: 10 MB limit, JPEG/PNG/WebP only,
  decompression-bomb guard, nothing written to disk.
- **No leakage.** Photos are split so no observer and no location appears in both training and
  test; the other-tree species are split by species.
- **Serverless fit.** Vercel rejects request bodies over 4.5 MB, so the app redraws photos to at
  most 1600 px JPEG in the browser before upload. rasterio is left out of the deployed function to
  stay under the 500 MB bundle limit; the climate rasters ship as `.npz` copies.
- **Tests and CI.** Backend and web test suites run in GitHub Actions on every pull request.

## Run it
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python scripts/fetch_climate.py        # ~310 MB download, writes ~3 MB of clipped rasters
uvicorn miti.api:app --port 8000       # trained models are included in models/
cd web && npm install && npm run dev   # http://localhost:5173
```
Internal package name is `miti`. Retrain from scratch: `fetch_occurrences.py`, `train_suitability.py`, `fetch_photos.py`,
then `notebooks/train_identify.py` (needs `pip install torch timm`). Tests: `pytest` and `cd web && npm test`.

## Limits worth knowing
Sightings are biased towards roads and reserves; the 2050 view is one model and one scenario, a
projection and not a forecast; and it ignores soil, fire, grazing and who planted what. Phone
photos can score lower than iNaturalist photos.

## Deploying to Vercel
The trained identification model and the climate rasters are not in git, so the deployed folder is
assembled on a machine that has them:

    python scripts/export_climate_npz.py          # rasterio-free copies of the climate rasters
    python scripts/stage_vercel.py <outdir> https://<your-project>.vercel.app
    cd <outdir> && vercel deploy --prod

`deploy/vercel/` holds the function entry point, `vercel.json` and the requirements. rasterio is left
out of the deployed function to stay under the 500 MB bundle limit; `miti.climate` reads the `.npz`
copies instead when it is not installed.
