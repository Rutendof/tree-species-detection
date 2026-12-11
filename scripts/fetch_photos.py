"""Download openly licensed photos, split without leakage, write manifest + attributions.
Usage: python scripts/fetch_photos.py"""
import json
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests
from PIL import Image

from miti import photos
from miti.config import DATA_DIR, SPECIES

PER_SPECIES = 300
SIZE = 384


def grab(row):
    dest = DATA_DIR / "photos" / row.species.replace(" ", "_") / f"{row.photo_id}.jpg"
    if dest.exists():
        return str(dest)
    try:
        # iNaturalist serves several sizes; ask for 'medium' to keep downloads small
        url = row.url.replace("/original.", "/medium.")
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".tmp")
        tmp.write_bytes(r.content)
        img = Image.open(tmp).convert("RGB")
        img.thumbnail((SIZE, SIZE))
        img.save(dest, quality=88)
        tmp.unlink()
        return str(dest)
    except Exception:
        return None


def main():
    keys = json.loads((DATA_DIR / "taxon_keys.json").read_text())
    frames = []
    for sp in SPECIES:
        df = photos.fetch_photo_records(int(keys[sp.name]), PER_SPECIES)
        df["species"] = sp.name
        print(f"{sp.name:28s} {len(df)} open-licence photos", flush=True)
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    with ThreadPoolExecutor(8) as ex:
        df["path"] = list(ex.map(grab, df.itertuples()))
    df = df.dropna(subset=["path"]).reset_index(drop=True)
    tr, va, te = photos.split(df)
    for name, part in (("train", tr), ("val", va), ("test", te)):
        part.assign(split=name).to_parquet(DATA_DIR / f"photos_{name}.parquet", index=False)
    pd.concat([tr.assign(split="train"), va.assign(split="val"), te.assign(split="test")]).to_parquet(
        DATA_DIR / "photos_manifest.parquet", index=False)
    lines = ["# Photo attributions", "", "Photos are from iNaturalist observers via GBIF, under the "
             "Creative Commons licences listed. Resized copies are used for model training only.", ""]
    lines += [f"- {r.species}: {r.creator} - {r.license} - {r.url}" for r in df.itertuples()]
    (DATA_DIR / "ATTRIBUTIONS.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"train {len(tr)}  val {len(va)}  test {len(te)}")


if __name__ == "__main__":
    main()
