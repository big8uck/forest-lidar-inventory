"""Severity and harvest per 20 m cell for squares A to D. Uses two public map services, no point clouds.

Writes data/fire/work/masks_<square>.npz and results/fire/masks.json. The harvest records themselves go only to
data/fire/work/harvest_records.json (not in git): we found no licence for that layer, so we cite it and do not copy it.
"""
import io
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import numpy as np
from PIL import Image
from skimage.draw import polygon2mask

from common import CELL, OUT, SIZE, SQUARES, WORK

FESM = "https://mapprod3.environment.nsw.gov.au/arcgis/rest/services/Fire/FESM/MapServer/export"
HARVEST = "https://services2.arcgis.com/iCBB4zKDwkw2iwDD/arcgis/rest/services/HFDHarvestHistory/FeatureServer/5/query"
COLOURS = np.array([[0, 100, 0], [244, 164, 96], [165, 42, 42], [0, 0, 0]])  # low, moderate, high, extreme
NAMES = ["unburnt", "low", "moderate", "high", "extreme"]
PX = 5            # severity picture, metres per pixel (the map has 10 m cells)
BUFFER = 20       # metres around harvested areas
SCAN1, SCAN2 = datetime(2018, 3, 26, tzinfo=timezone.utc), datetime(2022, 8, 1, tzinfo=timezone.utc)
# The open ground seen in the south-east of square A on a picture from February 2025 (metres from the square's corner).
CLEARED_A = (720, 0, 1000, 400)


def get(url, **q):
    return urllib.request.urlopen(url + "?" + urllib.parse.urlencode(q), timeout=90).read()


def severity(e, n, layer=4):
    k = SIZE // PX
    raw = get(FESM, bbox=f"{e},{n},{e + SIZE},{n + SIZE}", bboxSR=7855, imageSR=7855, size=f"{k},{k}", format="png32",
              transparent="true", layers=f"show:{layer}", dpi=96, f="image")
    a = np.array(Image.open(io.BytesIO(raw)).convert("RGBA"))[::-1]  # row 0 = south
    d = ((a[:, :, None, :3].astype(int) - COLOURS) ** 2).sum(-1)
    c = d.argmin(-1) + 1
    assert (d.min(-1)[a[:, :, 3] > 0] == 0).all(), "unknown colour"
    c[a[:, :, 3] == 0] = 0
    return c


def harvest(e, n):
    b = BUFFER
    q = json.loads(get(HARVEST, where="1=1", geometry=f"{e - b},{n - b},{e + SIZE + b},{n + SIZE + b}",
                       geometryType="esriGeometryEnvelope", inSR=7855, outSR=7855, spatialRel="esriSpatialRelIntersects",
                       outFields="*", f="json"))
    assert not q.get("exceededTransferLimit") and "features" in q, q.get("error")
    return q["features"]


def raster(feature, e, n, pad):
    """True where the polygon covers the 5 m pixel. Rings are combined with XOR, so holes work."""
    k = (SIZE + 2 * pad) // PX
    m = np.zeros((k, k), bool)
    for ring in feature["geometry"]["rings"]:
        r = np.array(ring)[:, :2]
        m ^= polygon2mask((k, k), np.c_[(r[:, 1] - n + pad) / PX - 0.5, (r[:, 0] - e + pad) / PX - 0.5])
    return m


def dilate(m, r):
    from scipy.ndimage import distance_transform_edt
    return distance_transform_edt(~m) * PX <= r if m.any() else m


def per_cell(a, f=np.mean):
    k = CELL // PX
    return f(a.reshape(SIZE // CELL, k, SIZE // CELL, k), axis=(1, 3))


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    out, records = {}, {}
    for s, (e, n) in SQUARES.items():
        sev = severity(e, n)
        share = np.stack([per_cell(sev == i) for i in range(5)])
        cls = np.where(share.max(0) >= 0.75, share.argmax(0), -1)  # -1 = mixed cell
        between = np.zeros((SIZE // PX,) * 2, bool)
        last = np.zeros((SIZE // PX,) * 2, int)  # year of the last harvest before the first scan
        events = []
        p = BUFFER
        feats = harvest(e, n)
        for f in feats:
            t = f["attributes"]["EventDate"]
            m = raster(f, e, n, p)
            inner = m[p // PX:-(p // PX), p // PX:-(p // PX)]
            when = datetime.fromtimestamp(t / 1000, timezone.utc) if t is not None else None
            events.append({"date": when and when.strftime("%Y-%m-%d"), "compartment": f["attributes"]["CptNo"],
                           "detail": f["attributes"]["HarvestDetails"], "percent_of_square": round(100 * float(inner.mean()), 1)})
            if when is None or datetime(2018, 1, 1, tzinfo=timezone.utc) <= when <= datetime(2022, 12, 31, tzinfo=timezone.utc):
                between |= dilate(m, BUFFER)[p // PX:-(p // PX), p // PX:-(p // PX)]
            elif when < SCAN1:
                last[inner] = np.maximum(last[inner], when.year)
        cleared = np.zeros((50, 50), bool)
        if s == "A":
            x0, y0, x1, y1 = (v // CELL for v in CLEARED_A)
            cleared[y0:y1, x0:x1] = True
        edge = np.ones((50, 50), bool)
        edge[1:-1, 1:-1] = False
        cut = per_cell(between, np.any)
        ok = ~(cut | cleared | edge)
        year = per_cell(last, np.max)
        np.savez(WORK / f"masks_{s}.npz", severity=cls, harvest=cut, cleared=cleared, edge=edge, usable=ok, last_harvest=year)
        other = {y: round(100 * float((severity(e, n, i) > 0).mean()), 2) for i, y in
                 ((2, "2017-18"), (3, "2018-19"), (5, "2020-21"), (6, "2021-22"), (7, "2022-23"))}
        out[s] = {"cells": 2500, "harvest_2018_to_2022": int(cut.sum()), "cleared_corner": int(cleared.sum()), "edge": int(edge.sum()),
                  "usable": int(ok.sum()), "usable_by_class": {k: int((ok & (cls == i)).sum()) for i, k in enumerate(NAMES)},
                  "usable_mixed": int((ok & (cls == -1)).sum()),
                  "other_fire_years_percent_burnt": other}
        records[s] = sorted(events, key=lambda v: v["date"] or "")
        print(s, json.dumps(out[s]))
    (OUT / "masks.json").write_text(json.dumps(out, indent=1))
    (WORK / "harvest_records.json").write_text(json.dumps(records, indent=1))
