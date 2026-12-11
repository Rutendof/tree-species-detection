# Tree Species Detection - design

## Intent and why
A portfolio project for a Software & Data Solutions Developer that is genuinely useful and
different from a plain tree-ID app. It must show data, ML and software work, run live with a free
link, and report its accuracy honestly. Useful to farms, schools and reforestation groups choosing
which trees to plant.

## What it does
1. **Identify**: leaf or bark photo -> species, top alternatives, calibrated confidence, and an
   explicit "not sure, ask an expert" answer when the model doubts itself.
2. **Suitability**: pick a point on a map -> ranked list of species likely to thrive there now.
3. **Plant for 2050** (the distinctive part): the same ranking under projected future climate,
   flagging species that thrive now but decline by 2050 and species that stay safe.

## Goals
- About 20 Southern African tree species at first (msasa, mopane, baobab, jacaranda, acacia, ...).
- Openly licensed data only; zero running cost; reproducible from the repo.
- Honest evaluation: test on locations the models never saw; report weak spots.
- Live demo (web app + API), tests, CI, Docker, and a case study for the portfolio site.

## Non-goals
- Not a botanical authority; not for edible/medicinal identification. Predictions guide, never replace.
- No user accounts, no storing uploaded photos, no paid services or API keys.
- No global coverage in v1 (Southern Africa only).

## Anti-goals (failure even if it "works")
- Confident wrong answers. Reporting accuracy on data the model has seen. Hiding that the 2050
  view is a model projection under one climate scenario, not a forecast.

## Approaches considered
- Photo ID only: quick, common, not distinctive.
- Suitability map only: useful, weak demo.
- **All three parts (chosen):** covers data/ML/software; the 2050 view is the differentiator.
  Costs about 3-4 weeks; mitigated by starting with 20 species.

## Decisions (builder's calls, changeable)
- Data: iNaturalist research-grade CC-licensed photos (via GBIF), GBIF occurrence records,
  WorldClim current and 2050 (CMIP6, one scenario) bioclimatic layers.
- ID model: pretrained vision backbone fine-tuned (timm/PyTorch) with temperature scaling and
  an abstain threshold; trained on free Kaggle GPUs, run on CPU at inference.
- Suitability: per-species gradient-boosted presence/background model on bioclim variables,
  evaluated with spatial block cross-validation (not random split).
- Stack: Python package + FastAPI; React + MapLibre front end; Docker; GitHub Actions CI;
  free deployment (Hugging Face Spaces for the API, Vercel for the web app).
- Local folder first; GitHub repo created only when the user says so. Nothing goes on the
  portfolio site until the user says "push live".

## Left to the builder
Exact species list (final 20), backbone choice, thresholds, UI layout, and the 2050 scenario
(default SSP2-4.5 mid-century) - documented in the case study.

## Risks
- GBIF/WorldClim downloads are large: stream and subset to Southern Africa.
- Photo domain shift (phone photos vs iNaturalist): report it, add a held-out phone-photo test.
- Sampling bias in occurrence data: use target-group background points; state the limitation.
