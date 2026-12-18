# Tree Species Detection

*Which tree is it, and which trees will still thrive here in 2050?*

**Live demo: https://tree-species-detection.vercel.app**

This app does two things for Southern African trees:

1. **Plant for 2050.** Click a spot on the map and it ranks 20 species by how well the climate suits
   them, today and under projected 2050 climate. Each species gets a verdict: a safe bet,
   declining, emerging, or a poor fit. Species whose maps are weaker are labelled low confidence.
2. **Identify a tree.** Upload a leaf or bark photo. It returns the most likely species with a
   calibrated confidence, and says "not sure" instead of guessing when it is not confident.

> Guidance only, not expert advice. Never decide whether a plant is safe to eat or use from this app.

## How it works
- **Data (all free, openly licensed):** GBIF tree sightings, iNaturalist photos (Creative Commons,
  attributed), WorldClim 2.1 bioclimatic layers, current and CMIP6 2041-2060 (ACCESS-CM2, SSP2-4.5).
- **Suitability:** one gradient-boosted model per species, presence vs target-group background on
  7 climate variables, one record per ~9 km cell, evaluated with spatial-block cross-validation.
- **Identification:** frozen DINOv2 features and a linear head, temperature-scaled. The head has 21
  classes: the 20 species plus an "Other tree" class learned from photos of 79 other species, so a
  tree the app does not know can be called out as one. An answer has four levels: "most likely",
  "possible match" (with a warning), "not sure" and "other tree". The thresholds are chosen on
  validation data (about 90% and 95% precision on known species). Photos are split so no observer
  and no location appears in both training and test, and the other-tree species are split by
  species, so the test uses trees the model never saw. `scripts/fetch_outsiders.py`,
  `notebooks/train_identify.py` and `scripts/eval_outsiders.py` reproduce this.
- **API:** FastAPI (`/identify`, `/outlook`, `/suitability`, `/species`, `/health`) with upload
  validation: 10 MB limit, JPEG/PNG/WebP only, decompression-bomb guard, nothing written to disk.
- **App:** React + MapLibre.

Measured results and limitations: [docs/EVALUATION.md](docs/EVALUATION.md).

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
