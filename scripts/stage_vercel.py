"""Assemble the folder that is deployed to Vercel, then run `vercel deploy --prod` from it.

    python scripts/stage_vercel.py <output dir> <site origin, e.g. https://tree-species-detection.vercel.app>

It builds the web app for that origin, and copies in the API package, the trained models and the two
climate rasters (as .npz, run scripts/export_climate_npz.py first). The trained identification model (models/identify/model.onnx) and data/climate are not
in git, so they must exist on the machine that runs this.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    out, origin = Path(argv[0]), argv[1].rstrip("/")
    need = [ROOT / "models/identify/model.onnx", ROOT / "data/climate/current.npz", ROOT / "data/climate/future2050.npz"]
    missing = [str(p.relative_to(ROOT)) for p in need if not p.exists()]
    if missing:
        print("missing:", ", ".join(missing), file=sys.stderr)
        return 1
    subprocess.run("npm run build", cwd=ROOT / "web", shell=True, check=True, env={**os.environ, "VITE_API_URL": origin + "/api"})
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "deploy/vercel", out)
    shutil.copytree(ROOT / "web/dist", out / "public")
    shutil.copytree(ROOT / "miti", out / "miti", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "models", out / "models")
    (out / "data/climate").mkdir(parents=True)
    for name in ("current.npz", "future2050.npz"):
        shutil.copy2(ROOT / "data/climate" / name, out / "data/climate" / name)
    print("staged in", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
