"""Download and clean occurrence records for every species: python scripts/fetch_occurrences.py"""
import pandas as pd

from miti import gbif
from miti.config import DATA_DIR, SPECIES


def main():
    DATA_DIR.mkdir(exist_ok=True)
    frames, keys = [], {}
    for sp in SPECIES:
        key = gbif.match_taxon_key(sp.name)
        keys[sp.name] = key
        df = gbif.fetch_occurrences(key)
        df["species"] = sp.name
        df = gbif.clean_occurrences(df)
        print(f"{sp.name:28s} key={key:<9d} {len(df):5d} clean records", flush=True)
        frames.append(df)
    pd.concat(frames).to_parquet(DATA_DIR / "occurrences.parquet", index=False)
    pd.Series(keys).to_json(DATA_DIR / "taxon_keys.json")


if __name__ == "__main__":
    main()
