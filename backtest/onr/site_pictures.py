#!/usr/bin/env python3
"""The Pictures page of the website (Dec 22 2026, for site v44 since Dec 23, for v45 and v46 since Dec 30, for v48 since Dec 31): makes the uploads out of the screenshots and writes site_v44_parts/pictures.csv.

usage: python3 -I site_pictures.py make SHOTS_DIR UPLOAD_DIR
       python3 -I site_pictures.py list UPLOAD_DIR IDS.json "Dec 23 2026" OUT.csv [OLD.csv]      (OLD.csv: the list before; pages without new pictures keep theirs)
  SHOTS_DIR   <page>-<view>-<part>.png, two picture dots for each dot of the page (view: computer, dark, phone)
  UPLOAD_DIR  gets <same name>.webp and small-<same name>.webp (the little ones the page shows first), and sizes.json
  IDS.json    {file name: the id it got when it was uploaded}
The pictures themselves are not in the repository, only the list of them."""
import csv
import json
import os
import re
import sys
from multiprocessing import Pool

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SMALL = {"computer": 480, "dark": 480, "phone": 300}   # width of the little ones, in picture dots


def shrink(job):
    src, dst, view = job
    im = Image.open(src).convert("RGB")
    im.save(os.path.join(dst, os.path.basename(src)[:-4] + ".webp"), "WEBP", quality=86, method=6)
    w = SMALL[view]
    ratio = 2.0 if view == "phone" else 1.25              # the page shows the top of it in this shape
    top = im.crop((0, 0, im.width, min(im.height, round(im.width * ratio))))
    top.resize((w, round(w * top.height / top.width)), Image.LANCZOS).save(os.path.join(dst, "small-" + os.path.basename(src)[:-4] + ".webp"), "WEBP", quality=80, method=6)
    return os.path.basename(src)[:-4], im.width, im.height


def make(src, dst):
    os.makedirs(dst, exist_ok=True)
    jobs = [(os.path.join(src, f), dst, f.rsplit("-", 2)[1]) for f in sorted(os.listdir(src)) if f.endswith(".png")]
    with Pool(4) as p:
        sizes = {n: [w, h] for n, w, h in p.map(shrink, jobs, chunksize=1)}
    json.dump(sizes, open(os.path.join(dst, "sizes.json"), "w"), indent=1)
    size = lambda small: sum(os.path.getsize(os.path.join(dst, f)) for f in os.listdir(dst) if f.endswith(".webp") and f.startswith("small-") == small)  # noqa: E731
    print(f"{len(sizes)} pictures, {size(False) / 1e6:.1f} MB, and as many small ones, {size(True) / 1e6:.1f} MB")


def listing(dst, ids, taken, out, old=None):
    import site_v48
    S = site_v48.V44                                       # the pages, the new one among them
    sizes, ids = json.load(open(os.path.join(dst, "sizes.json"))), json.load(open(ids))
    names, rows = dict(S.TABS), []
    before = list(csv.DictReader(open(old, encoding="utf-8"))) if old else []
    kept = 0
    for view in S.VIEWS:
        for page, _ in S.TABS:
            mine = sorted((n for n in sizes if re.fullmatch(rf"{page}-{view}-\d+", n)), key=lambda n: int(n.rsplit("-", 1)[1]))
            if not mine:
                keep = [r for r in before if (r["view"], r["page"]) == (view, page)]
                rows, kept = rows + keep, kept + len(keep)
            for k, n in enumerate(mine, 1):
                rows.append(dict(id=n, page=page, name=names[page], view=view, part=k, parts=len(mine), picture="/_blob/" + ids[n + ".webp"], small="/_blob/" + ids[f"small-{n}.webp"],
                                 width_px=sizes[n][0], height_px=sizes[n][1], taken=taken))
    assert len(rows) == len(sizes) + kept
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} pictures listed in {out}")


if __name__ == "__main__":
    make(*sys.argv[2:4]) if sys.argv[1] == "make" else listing(*sys.argv[2:7])
