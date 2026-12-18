"""Download openly licensed photos of trees that are NOT among the 20 species, to test and tune 'not sure'.
Usage: python scripts/fetch_outsiders.py        (writes data/outsiders/<species>/*.jpg and a manifest)"""
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests
from PIL import Image

from miti import gbif, photos
from miti.config import DATA_DIR

PER_SPECIES = 25
SIZE = 384
# Common trees a user might photograph that the model does not know: planted, temperate and tropical.
OUTSIDERS = [
    "Sequoia sempervirens", "Sequoiadendron giganteum", "Quercus robur", "Quercus rubra", "Pinus sylvestris",
    "Pinus radiata", "Eucalyptus globulus", "Acer saccharum", "Acer platanoides", "Betula pendula",
    "Fagus sylvatica", "Salix babylonica", "Cocos nucifera", "Mangifera indica", "Ficus benghalensis",
    "Platanus occidentalis", "Picea abies", "Cupressus sempervirens", "Ulmus americana", "Tilia cordata",
    "Populus nigra", "Olea europaea", "Araucaria araucana", "Ginkgo biloba", "Liriodendron tulipifera",
    "Grevillea robusta", "Delonix regia", "Spathodea campanulata", "Azadirachta indica", "Psidium guajava",
    "Persea americana", "Phoenix dactylifera", "Tamarindus indica", "Moringa oleifera", "Syzygium cumini",
    "Terminalia catappa",
    # Southern African trees that are not among the 20: the realistic look-alikes
    "Ziziphus mucronata", "Peltophorum africanum", "Albizia versicolor", "Lonchocarpus capassa",
    "Combretum molle", "Combretum zeyheri", "Strychnos spinosa", "Schotia brachypetala",
    "Erythrina lysistemon", "Euclea divinorum", "Dombeya rotundifolia", "Ximenia americana",
    "Piliostigma thonningii", "Syzygium guineense", "Hyphaene petersiana", "Vachellia xanthophloea",
    "Vachellia sieberiana", "Senegalia galpinii", "Spirostachys africana", "Philenoptera violacea",
    "Faurea saligna", "Uapaca kirkiana", "Parinari curatellifolia", "Brachystegia boehmii",
    "Cussonia arborea", "Kirkia acuminata", "Commiphora mollis", "Sterculia africana", "Ficus ingens",
    "Ficus natalensis", "Ficus thonningii", "Trichilia emetica",
    # planted and widespread elsewhere
    "Eucalyptus camaldulensis", "Pinus patula", "Melia azedarach", "Cupressus lusitanica",
    "Casuarina equisetifolia", "Bauhinia variegata", "Leucaena leucocephala", "Senna siamea",
    "Quercus ilex", "Castanea sativa", "Aesculus hippocastanum", "Magnolia grandiflora",
]


def grab(row):
    dest = DATA_DIR / "outsiders" / row.species.replace(" ", "_") / f"{row.photo_id}.jpg"
    if dest.exists():
        return str(dest)
    try:
        r = requests.get(row.url.replace("/original.", "/medium."), timeout=30)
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
    frames = []
    for name in OUTSIDERS:
        try:
            df = photos.fetch_photo_records(gbif.match_taxon_key(name), PER_SPECIES)
        except Exception as e:
            print(name, "skipped:", e)
            continue
        df["species"] = name
        print(f"{name:28s} {len(df)}", flush=True)
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    with ThreadPoolExecutor(8) as ex:
        df["path"] = list(ex.map(grab, df.itertuples()))
    df = df.dropna(subset=["path"]).reset_index(drop=True)
    df.to_parquet(DATA_DIR / "outsiders_manifest.parquet", index=False)
    print("total", len(df))


if __name__ == "__main__":
    main()
