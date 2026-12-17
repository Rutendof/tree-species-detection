"""HTTP API: identify a photo, rank species for a point, compare now vs 2050."""
from __future__ import annotations

import asyncio
import io
import json
import os
from collections.abc import Callable

import numpy as np
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from . import climate, future, suitability
from .config import BBOX, MODELS_DIR, SPECIES
from .identify import Identifier
from .security import BodyLimitMiddleware, RateLimit, RateLimitMiddleware, SecurityHeadersMiddleware

MAX_UPLOAD = 10 * 1024 * 1024
ALLOWED = {"JPEG", "PNG", "WEBP"}
MAX_PIXELS = 40_000_000  # reject before decoding: a small file can expand to gigabytes
Image.MAX_IMAGE_PIXELS = MAX_PIXELS
NOTE = ("Guidance only, not expert advice. The 2050 view is a model projection under one "
        "climate scenario (SSP2-4.5, ACCESS-CM2), not a forecast.")


def reliability_label(auc: float | None) -> str:
    """How far to trust a species' map, from its spatial-block cross-validated AUC."""
    if auc is None:
        return "unknown"
    return "good" if auc >= 0.8 else "moderate" if auc >= 0.7 else "low"


DEFAULT_LIMITS = {"global": (120, 60), "identify": (12, 60), "range": (30, 60)}  # (requests, seconds) per client
DEV_ORIGINS = "http://localhost:5173,http://localhost:4177,http://127.0.0.1:5173,http://127.0.0.1:4177"


def create_app(identifier: Identifier | None = None, models: dict | None = None,
               sampler: Callable = climate.sample, reliability: dict | None = None,
               limits: dict | None = None, trust_proxy: bool | None = None,
               identify_concurrency: int | None = None) -> FastAPI:
    docs = os.environ.get("MITI_DOCS") == "1"  # API docs are an attack-surface map: off unless asked for
    app = FastAPI(title="Tree Species Detection", version="0.1.0",
                  docs_url="/docs" if docs else None, redoc_url=None, openapi_url="/openapi.json" if docs else None)
    lim = {**DEFAULT_LIMITS, **(limits or {})}
    trust_proxy = os.environ.get("MITI_TRUST_PROXY") == "1" if trust_proxy is None else trust_proxy
    mk = lambda k: RateLimit(*lim[k]) if k in lim else None  # noqa: E731
    # added innermost first: CORS, then rate limit, body limit, and security headers outermost
    origins = [o.strip() for o in os.environ.get("MITI_CORS", DEV_ORIGINS).split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"],
                       allow_headers=["content-type"], max_age=600)
    app.add_middleware(RateLimitMiddleware, overall=mk("global"), trust_proxy=trust_proxy,
                       rules=[("/identify", mk("identify")), ("/range", mk("range"))])
    app.add_middleware(BodyLimitMiddleware, limits=[("/identify", MAX_UPLOAD + 64 * 1024)])
    app.add_middleware(SecurityHeadersMiddleware, trust_proxy=trust_proxy)
    slots = asyncio.Semaphore(int(os.environ.get("MITI_IDENTIFY_SLOTS", "2")) if identify_concurrency is None else identify_concurrency)
    ranges: dict = {}  # (species, step) -> response; keys are bounded by species x allowed steps
    state = {"identifier": identifier, "models": models, "auc": reliability}

    def get_auc() -> dict:
        if state["auc"] is None:
            f = MODELS_DIR / "suitability_metrics.json"
            m = json.loads(f.read_text()) if f.exists() else {}
            state["auc"] = {k: v["auc"] for k, v in m.items()}
        return state["auc"]

    def get_models() -> dict:
        if state["models"] is None:
            state["models"] = suitability.load_models(MODELS_DIR / "suitability")
        return state["models"]

    def get_identifier() -> Identifier:
        if state["identifier"] is None:
            path = MODELS_DIR / "identify"
            if not (path / "model.onnx").exists():
                raise HTTPException(503, "identification model is not available")
            state["identifier"] = Identifier.load(path)
        return state["identifier"]

    lon_q = Query(..., ge=-180, le=180)
    lat_q = Query(..., ge=-90, le=90)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/species")
    def species():
        have = set(get_models())
        return [{"name": s.name, "common": s.common, "suitability": s.name in have} for s in SPECIES]

    @app.post("/identify")
    async def identify_photo(image: UploadFile = File(...)):
        if slots.locked():  # shed load instead of queueing unbounded CPU-heavy work
            raise HTTPException(503, "busy, try again shortly", headers={"Retry-After": "3"})
        data = await image.read(MAX_UPLOAD + 1)
        if len(data) > MAX_UPLOAD:
            raise HTTPException(413, "image is larger than 10 MB")
        try:
            img = Image.open(io.BytesIO(data))
            if img.format not in ALLOWED:
                raise HTTPException(415, "only JPEG, PNG or WebP images are accepted")
            if img.width * img.height > MAX_PIXELS:
                raise HTTPException(413, "image dimensions are too large")
            if getattr(img, "n_frames", 1) > 1:
                raise HTTPException(415, "animated images are not accepted")
            img.load()
        except Image.DecompressionBombError:
            raise HTTPException(413, "image dimensions are too large") from None
        except (UnidentifiedImageError, OSError):
            raise HTTPException(415, "the file is not a valid image") from None
        async with slots:
            pred = await run_in_threadpool(get_identifier().predict, img)  # keep the event loop free
        return {"abstain": pred.abstain, "level": pred.level, "reason": pred.reason,
                "top": [{"name": n, "confidence": round(c, 4)} for n, c in pred.top], "note": NOTE}

    @app.get("/suitability")
    def suitability_at(lon: float = lon_q, lat: float = lat_q, period: str = Query("now", pattern="^(now|2050)$")):
        try:
            env = _env(lon, lat, "current" if period == "now" else "2050", sampler)
        except future.OutsideCoverage:
            return JSONResponse({"error": "outside_coverage"}, status_code=400)
        ranked = suitability.rank_species(env, get_models())
        return {"period": period, "species": [{"name": n, "score": round(s, 3)} for n, s in ranked],
                "note": NOTE}

    @app.get("/outlook")
    def outlook(lon: float = lon_q, lat: float = lat_q):
        try:
            rows = future.compare(lon, lat, get_models(), sampler=sampler)
        except future.OutsideCoverage:
            return JSONResponse({"error": "outside_coverage"}, status_code=400)
        return {"species": [{"name": r.name, "now": r.now, "in_2050": r.in_2050, "verdict": r.verdict,
                             "reliability": reliability_label(get_auc().get(r.name))}
                            for r in rows], "note": NOTE}

    @app.get("/range")
    def species_range(species: str = Query(..., min_length=1, max_length=80), step: float = Query(0.5, ge=0.5, le=5)):
        """Suitability of one species on a coarse grid, now and in 2050, for drawing on the map."""
        model = get_models().get(species)
        if model is None:
            raise HTTPException(404, "unknown species")
        step = round(step * 2) / 2  # snap to half-degrees so the cache cannot be flooded with distinct keys
        if (species, step) in ranges:
            return ranges[(species, step)]
        min_lon, min_lat, max_lon, max_lat = BBOX
        lons = np.arange(min_lon, max_lon + 1e-9, step)
        lats = np.arange(min_lat, max_lat + 1e-9, step)
        pts = np.array([(x, y) for y in lats for x in lons])
        env_now, env_later = sampler(pts, "current"), sampler(pts, "2050")
        ok = ~(np.isnan(env_now).any(axis=1) | np.isnan(env_later).any(axis=1))
        pts, env_now, env_later = pts[ok], env_now[ok], env_later[ok]
        if not len(pts):
            return {"species": species, "step": step, "cells": []}
        now, later = suitability.predict(model, env_now), suitability.predict(model, env_later)
        cells = [[round(float(x), 2), round(float(y), 2), round(float(a), 2), round(float(b), 2)]
                 for (x, y), a, b in zip(pts, now, later)]
        ranges[(species, step)] = {"species": species, "step": step, "cells": cells}
        return ranges[(species, step)]

    return app


def _env(lon: float, lat: float, period: str, sampler: Callable) -> np.ndarray:
    from .config import in_bbox
    if not in_bbox(lon, lat):
        raise future.OutsideCoverage("outside the study area")
    env = sampler(np.array([[lon, lat]]), period)
    if np.isnan(env).any():
        raise future.OutsideCoverage("no climate data here")
    return env


app = create_app()  # models load lazily on first request
