"""OSM pilot: index for a few test boxes, OSM land polygons vs Natural Earth land.

Only coast inside the box is counted (segments with their midpoint inside); whole
polygons are read, so box edges never become coast. Measures runtime and how far
the index moves between sources at each resolution.
usage: py -I pilot_osm.py <osm_zip> <ne_dir> <out_csv> [--rot 10]
"""
import argparse, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
import pyogrio
import shapely
from shapely.geometry import Polygon, MultiPolygon

sys.path.insert(0, str(Path(__file__).parent))
import core

BOXES = {
    "Norway west coast (fjords)": (4.0, 58.5, 9.0, 63.0),
    "Aegean": (22.0, 35.0, 28.5, 41.0),
    "Maldives (atolls)": (72.5, -1.0, 74.0, 7.5),
    "Gambia estuary": (-17.0, 13.0, -13.5, 14.0),
}
RES = [4, 5, 6, 7]


def rings_of(gdf_geoms, box):
    """Runs of each outer ring that touch the box (keeps memory low for huge polygons)."""
    x0, y0, x1, y1 = box
    out = []
    for g in gdf_geoms:
        for p in ([g] if isinstance(g, Polygon) else list(g.geoms) if isinstance(g, MultiPolygon) else []):
            r = shapely.get_coordinates(p.exterior)
            vin = (r[:, 0] >= x0) & (r[:, 0] <= x1) & (r[:, 1] >= y0) & (r[:, 1] <= y1)
            if not vin.any():
                continue
            sin = vin[:-1] | vin[1:]  # segment touches the box
            idx = np.flatnonzero(sin)
            if len(idx) == 0:
                continue
            br = np.flatnonzero(np.diff(idx) > 1) + 1
            for run in np.split(idx, br):
                out.append(r[run[0]:run[-1] + 2].copy())
            del r
    return out


def box_index(rings, box, rot, seed=3):
    x0, y0, x1, y1 = box
    lo, la, w, rid, poly = [], [], [], [], 0.0
    per_res = {}
    Ls = []
    for r in rings:
        L = core.segment_lengths(r)
        mid = (r[:-1] + r[1:]) / 2
        inside = (mid[:, 0] >= x0) & (mid[:, 0] <= x1) & (mid[:, 1] >= y0) & (mid[:, 1] <= y1)
        L = np.where(inside, L, 0.0)
        Ls.append(L); poly += L.sum()
    rng = np.random.default_rng(seed)
    rots = [core.rotation(rng) for _ in range(rot)]
    for res in RES:
        sp = core.edge_km(res) / core.SAMPLES_PER_EDGE
        parts = [core.resample(r, sp, L) for r, L in zip(rings, Ls) if L.sum() > 0]
        if not parts:
            per_res[res] = 0.0; continue
        lo = np.concatenate([p[0] for p in parts]); la = np.concatenate([p[1] for p in parts])
        w = np.concatenate([p[2] for p in parts])
        rid = np.concatenate([np.full(len(p[0]), i) for i, p in enumerate(parts)])
        z = np.zeros(len(lo), dtype=np.int64)
        per_res[res] = float(np.mean([core.index_km(lo, la, w, z, rid, res, R, 1)[0][0] for R in rots]))
    return poly, per_res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("osm_zip"); ap.add_argument("ne_dir"); ap.add_argument("out_csv")
    ap.add_argument("--rot", type=int, default=10)
    a = ap.parse_args()
    rows = []
    for name, box in BOXES.items():
        for src in ("Natural Earth 10m", "OpenStreetMap"):
            t = time.time()
            if src == "OpenStreetMap":
                df = pyogrio.read_dataframe(a.osm_zip, bbox=box)
            else:
                df = pd.concat([pyogrio.read_dataframe(f"/vsizip/{a.ne_dir}/ne_10m_land.zip", bbox=box),
                                pyogrio.read_dataframe(f"/vsizip/{a.ne_dir}/ne_10m_minor_islands.zip", bbox=box)])
            rings = rings_of(df.geometry.values, box); del df
            nv = sum(len(r) for r in rings)
            poly, idx = box_index(rings, box, a.rot)
            row = {"box": name, "source": src, "runs": len(rings), "vertices": nv, "polyline_km": round(poly)}
            row.update({f"km_r{r}": round(idx[r]) for r in RES})
            row["seconds"] = round(time.time() - t)
            rows.append(row); print(row, flush=True)
    out = pd.DataFrame(rows); out.to_csv(a.out_csv, index=False)
    piv = out.pivot(index="box", columns="source")
    print("\nOSM / Natural Earth ratio:")
    for c in ["polyline_km"] + [f"km_r{r}" for r in RES]:
        print(c, (piv[c]["OpenStreetMap"] / piv[c]["Natural Earth 10m"]).round(2).to_dict())


if __name__ == "__main__":
    main()
