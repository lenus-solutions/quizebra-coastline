"""Quizebra coastline index from Natural Earth 10m (prototype) - see core.py for the method.

Coast = outer edge of the world's land (all units plus minor islands, unioned).
Water enclosed by land is not sea ("sea = water connected to the world ocean"): the
Caspian is a hole of the land union, and islands inside such a hole are dropped too.
Its shore is reported separately (enclosed_shore_km, polyline length).
Coast samples go to the nearest unit boundary on the sphere (KD-tree on 3D points).

usage: py -I compute.py <ne_dir> <out_dir> [--res 4 5 6 7] [--rot 20]
"""
import argparse, csv, json, math, sys, time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, MultiPolygon
from shapely.prepared import prep

sys.path.insert(0, str(Path(__file__).parent))
from units import load_units
import core

ROOT = Path(__file__).resolve().parents[1]
CM = core.inputs_dir()
MIN_HOLE_DEG2 = 0.01   # smaller holes are slivers between country polygons
BOUNDARY_SPACING_KM = 0.3
ISLAND_KM = 1.0        # rings farther than this from any unit boundary are reviewed


def polys(g):
    if isinstance(g, Polygon):
        return [g]
    if isinstance(g, MultiPolygon):
        return list(g.geoms)
    return [p for x in g.geoms for p in polys(x)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne_dir"); ap.add_argument("out_dir")
    ap.add_argument("--res", type=int, nargs="+", default=[4, 5, 6, 7])
    ap.add_argument("--rot", type=int, default=20)
    ap.add_argument("--seed", type=int, default=20261211)
    a = ap.parse_args()
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    log = lambda m: print(f"[{time.time()-t0:5.0f}s] {m}", flush=True)

    c197 = {r["iso3"]: r["name"] for r in csv.DictReader(open(CM / "countries.csv", encoding="utf-8"))}
    units = load_units(a.ne_dir, c197).reset_index(drop=True)
    ulist = list(units.unit); uidx = {u: i for i, u in enumerate(ulist)}; NU = len(ulist)
    log(f"{NU} units")

    # ---- land, holes, coast rings
    islands = gpd.read_file(f"zip://{a.ne_dir}/ne_10m_minor_islands.zip")[["geometry"]]
    land = pd.concat([units[["geometry"]], islands], ignore_index=True).geometry.make_valid().union_all()
    lp = polys(land)
    holes = [Polygon(h) for p in lp for h in p.interiors]
    big_holes = [h for h in holes if h.area >= MIN_HOLE_DEG2]
    hp = [prep(h) for h in big_holes]
    coast_rings, dropped = [], 0
    for p in lp:
        rp = p.representative_point()
        if any(h.contains(rp) for h in hp):
            dropped += 1
            continue
        coast_rings.append(np.asarray(p.exterior.coords))
    shore_rings = [np.asarray(h.exterior.coords) for h in big_holes]
    for h in big_holes:
        c = h.representative_point(); log(f"enclosed water kept out: {c.x:.1f},{c.y:.1f} area {h.area:.1f} deg2")
    log(f"{len(coast_rings)} coast rings, {dropped} islands inside enclosed water dropped, "
        f"{len(holes)-len(big_holes)} sliver holes ignored")

    # ---- unit boundary points for nearest-unit assignment
    bx, bu = [], []
    for i, g in enumerate(units.geometry):
        for p in polys(g):
            for r in [p.exterior, *p.interiors]:
                r = np.asarray(r.coords)
                lo, la, _, _ = core.resample(r, BOUNDARY_SPACING_KM)
                bx.append(core.to_xyz(lo, la)); bu.append(np.full(len(lo), i))
    bx = np.concatenate(bx); bu = np.concatenate(bu)
    tree = cKDTree(bx)
    log(f"KD-tree on {len(bx):,} unit boundary points")

    def assign(rings):
        """unit per segment of each ring, polyline km per unit, distance of each ring to its unit"""
        seg_units, Ls, ring_d = [], [], []
        for r in rings:
            L = core.segment_lengths(r)
            mid = (r[:-1] + r[1:]) / 2
            d, k = tree.query(core.to_xyz(mid[:, 0], mid[:, 1]))
            seg_units.append(bu[k]); Ls.append(L); ring_d.append(d.min() * 6371.0)
        return seg_units, Ls, np.array(ring_d)

    seg_units, seg_L, ring_d = assign(coast_rings)
    polyline = np.zeros(NU)
    for su, L in zip(seg_units, seg_L):
        polyline += np.bincount(su, weights=L, minlength=NU)
    sh_units, sh_L, _ = assign(shore_rings)
    shore = np.zeros(NU)
    for su, L in zip(sh_units, sh_L):
        shore += np.bincount(su, weights=L, minlength=NU)
    log(f"polyline world {polyline.sum():,.0f} km, enclosed shore {shore.sum():,.0f} km")

    # ---- review list: rings not touching any unit (islets assigned by distance)
    rev = []
    for i in np.flatnonzero(ring_d > ISLAND_KM):
        r = coast_rings[i]; c = r.mean(axis=0)
        d, k = tree.query(core.to_xyz(np.array([c[0]]), np.array([c[1]])), k=400)
        d, k = d[0] * 6371.0, k[0]
        u1 = bu[k[0]]; other = np.flatnonzero(bu[k] != u1)
        u2, d2 = (ulist[bu[k[other[0]]]], d[other[0]]) if len(other) else ("", np.nan)
        rev.append({"lon": round(c[0], 4), "lat": round(c[1], 4), "coast_km": round(seg_L[i].sum(), 2),
                    "unit": ulist[np.bincount(seg_units[i]).argmax()], "dist_km": round(ring_d[i], 1),
                    "second_unit": u2, "second_dist_km": round(d2, 1) if d2 == d2 else "",
                    "ambiguous": bool(len(other) and d2 < 1.5 * d[0])})
    rdf = pd.DataFrame(rev).sort_values("coast_km", ascending=False)
    rdf.to_csv(out / "island_review.csv", index=False)
    log(f"{len(rdf)} islands assigned by distance ({rdf.coast_km.sum():,.0f} km), {int(rdf.ambiguous.sum())} ambiguous")

    # ---- index per resolution and grid placement
    rng = np.random.default_rng(a.seed)
    rots = [np.eye(3)] + [core.rotation(rng) for _ in range(a.rot - 1)]
    result, world = {}, {}
    for res in a.res:
        sp = core.edge_km(res) / core.SAMPLES_PER_EDGE
        lo, la, w, ui, rid = [], [], [], [], []
        for ri, (r, su, L) in enumerate(zip(coast_rings, seg_units, seg_L)):
            x, y, ww, seg = core.resample(r, sp, L)
            lo.append(x); la.append(y); w.append(ww); ui.append(su[seg]); rid.append(np.full(len(x), ri))
        lo, la, w, ui, rid = map(np.concatenate, (lo, la, w, ui, rid))
        km = np.zeros((len(rots), NU)); cs = np.zeros((len(rots), NU)); wk = np.zeros(len(rots))
        for k, R in enumerate(rots):
            km[k], cs[k], wk[k] = core.index_km(lo, la, w, ui, rid, res, R, NU)
        result[res] = (km, cs); world[res] = wk
        log(f"res {res}: {len(lo):,} samples, world {wk.mean():,.0f} km (se {wk.std(ddof=1)/math.sqrt(len(wk)):,.0f})")

    # ---- outputs
    n = len(rots)
    se = lambda x: x.std(ddof=1, axis=0) / math.sqrt(n)
    U = pd.DataFrame({"unit": ulist, "name": units.name, "counted_in": units.counted_in,
                      "polyline_km": polyline.round(1), "enclosed_shore_km": shore.round(1)})
    for res in a.res:
        km, cs = result[res]
        U[f"km_r{res}"] = km.mean(axis=0).round(1)
        U[f"km_r{res}_se"] = se(km).round(2)
        U[f"cells_r{res}"] = cs.mean(axis=0).round(2)
    U.to_csv(out / "units.csv", index=False, encoding="utf-8")

    fb = {r["iso3"]: float(r["value"]) for r in csv.DictReader(open(CM / "values.csv", encoding="utf-8")) if r["metric_id"] == "coastline_km"}
    rows = []
    for iso, name in sorted(c197.items()):
        mem = [uidx[u] for u in ulist if units.counted_in[uidx[u]] == iso]
        r = {"iso3": iso, "name": name, "units": " ".join(ulist[m] for m in mem), "factbook_km": fb.get(iso),
             "polyline_km": round(polyline[mem].sum(), 1), "enclosed_shore_km": round(shore[mem].sum(), 1)}
        for res in a.res:
            per = result[res][0][:, mem].sum(axis=1)
            r[f"km_r{res}"] = round(per.mean(), 1); r[f"km_r{res}_se"] = round(per.std(ddof=1) / math.sqrt(n), 2)
        rows.append(r)
    pd.DataFrame(rows).to_csv(out / "countries.csv", index=False, encoding="utf-8")

    W = pd.DataFrame([{"res": res, "ruler_km": round(core.ruler_km(res), 2), "world_km": round(world[res].mean()),
                       "world_km_se": round(world[res].std(ddof=1) / math.sqrt(n)),
                       "sum_units_km": round(result[res][0].sum(axis=1).mean())} for res in a.res])
    W.to_csv(out / "world.csv", index=False)
    json.dump({"source": "Natural Earth 10m (map units, disputed areas, minor islands)", "res": a.res,
               "rotations": n, "seed": a.seed, "samples_per_edge": core.SAMPLES_PER_EDGE, "stride": core.STRIDE,
               "polyline_world_km": float(polyline.sum()), "runtime_s": round(time.time() - t0)},
              open(out / "run.json", "w"), indent=1)
    print(W.to_string(index=False))
    log("done")


if __name__ == "__main__":
    main()
