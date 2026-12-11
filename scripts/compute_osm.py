"""Quizebra coastline index from OpenStreetMap land polygons (final run).

Same method as compute.py (see core.py), built to stream a 1.3 GB shapefile:
  pass 1  find water enclosed by land (Caspian) among polygon holes
  pass 2  per chunk of polygons: drop islands inside enclosed water, assign every coast
          segment to a unit, write resampled coast samples per resolution to disk
  pass 3  per resolution and grid placement: H3 cells from the samples on disk
Unit assignment per segment:
  1. within NEAR_KM of a Natural Earth unit boundary -> that unit (mainland coasts,
     keeps the political units decided for Natural Earth: Crimea, Western Sahara ...)
  2. otherwise the Marine Regions land+EEZ zone the segment lies in (islands, fjords)
  3. joint or overlapping-claim zones, or zones not mapped to a unit -> nearest unit
usage: py -I compute_osm.py <osm_shp> <ne_dir> <mr_shp> <out_dir> [--res 4 5 6 7] [--rot 20] [--limit N]
"""
import argparse, csv, json, math, sys, time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import shapely
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, MultiPolygon

sys.path.insert(0, str(Path(__file__).parent))
from units import load_units
import core

ROOT = Path(__file__).resolve().parents[1]
CM = core.inputs_dir()
MIN_HOLE_DEG2 = 0.01
NEAR_KM = 3.0
CHUNK = 20000
SCS = -2
SCS_SPLIT_LAT = 12.5  # Overlapping claim zone in the South China Sea: north Paracel, south Spratly
R_EARTH = 6371.0
MR_NAME_TO_UNIT = {
    "Azores": "PRT", "Madeira": "PRT", "Hawaii": "USA", "Alaska": "USA", "Trinidade": "BRA",
    "Galapagos": "ECU", "Easter Island": "CHL", "Canary Islands": "ESP", "Andaman and Nicobar": "IND",
    "Prince Edward Islands": "ZAF", "Macquarie Island": "AUS", "Clipperton Island": "CLIPPERTON",
    "Serranilla Bank": "SERRANILLA", "Bajo Nuevo Bank": "BAJONUEVO", "Serrana Bank": "COL",
    "Oecusse": "TLS", "Antarctica": "ATA", "Chagos Archipelago": "IOT",
}


def polys(g):
    if isinstance(g, Polygon):
        return [g]
    if isinstance(g, MultiPolygon):
        return list(g.geoms)
    if hasattr(g, "geoms"):
        return [p for x in g.geoms for p in polys(x)]
    return []


PIECE = 1_000_000


def pieces(r):
    """split huge rings into polylines of at most PIECE vertices (sharing end vertices)"""
    if len(r) <= PIECE:
        return [r]
    return [r[i:i + PIECE + 1] for i in range(0, len(r) - 1, PIECE)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("osm_shp"); ap.add_argument("ne_dir"); ap.add_argument("mr_shp"); ap.add_argument("out_dir")
    ap.add_argument("--res", type=int, nargs="+", default=[4, 5, 6, 7])
    ap.add_argument("--rot", type=int, default=20)
    ap.add_argument("--seed", type=int, default=20261211)
    ap.add_argument("--limit", type=int, default=0, help="test: only the first N polygons")
    a = ap.parse_args()
    out = Path(a.out_dir); tmp = out / "samples"; tmp.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    log = lambda m: print(f"[{time.time()-t0:6.0f}s] {m}", flush=True)

    c197 = {r["iso3"]: r["name"] for r in csv.DictReader(open(CM / "countries.csv", encoding="utf-8"))}
    units = load_units(a.ne_dir, c197).reset_index(drop=True)
    ulist = list(units.unit); uidx = {u: i for i, u in enumerate(ulist)}; NU = len(ulist)

    # Natural Earth unit boundaries -> KD-tree on the unit sphere
    bx, bu = [], []
    for i, g in enumerate(units.geometry):
        for p in polys(g):
            for r in [p.exterior, *p.interiors]:
                lo, la, _, _ = core.resample(np.asarray(r.coords), 0.3)
                bx.append(core.to_xyz(lo, la)); bu.append(np.full(len(lo), i, dtype=np.int16))
    bx = np.concatenate(bx); bu = np.concatenate(bu); tree = cKDTree(bx); del bx
    log(f"{NU} units, KD-tree on {len(bu):,} boundary points")

    # Marine Regions zones -> unit (or -1 = use nearest unit)
    mr = gpd.read_file(a.mr_shp)
    def mr_unit(r):
        if r.UNION == "Overlapping claim South China Sea":
            return SCS  # Paracel / Spratly by latitude, see split_scs
        if r.POL_TYPE in ("Overlapping claim", "Joint regime (EEZ)") or isinstance(r.TERRITORY2, str):
            return -1
        if r.UNION in MR_NAME_TO_UNIT:
            return uidx[MR_NAME_TO_UNIT[r.UNION]]
        return uidx.get(r.ISO_TER1, -1)
    mr_u = np.array([mr_unit(r) for r in mr.itertuples()])
    # units without a zone of their own (Hong Kong, Coral Sea Is., Crimea ...): an islet whose
    # nearest Natural Earth unit is one of them keeps that unit instead of the parent's zone
    nozone = np.array([i not in set(mr_u[mr_u >= 0]) for i in range(NU)])
    mr_tree = shapely.STRtree(mr.geometry.values)
    log(f"Marine Regions: {len(mr)} zones, {int((mr_u >= 0).sum())} mapped to a unit")

    def nearest(lon, lat):
        d, k = tree.query(core.to_xyz(lon, lat))
        return d * R_EARTH, bu[k]

    def zone_unit(lon, lat):
        """unit from the Marine Regions zone, -1 if joint/overlap/none"""
        pts = shapely.points(lon, lat)
        res = np.full(len(lon), -1, dtype=np.int32)
        pi, zi = mr_tree.query(pts, predicate="intersects")
        if len(pi):
            first = pd.Series(zi, index=pi).groupby(level=0).first()
            res[first.index.values] = mr_u[first.values]
        return res

    # ---- pass 1: enclosed water
    info = pyogrio.read_info(a.osm_shp)
    nfeat = info["features"] if not a.limit else min(a.limit, info["features"])
    holes = []
    for s in range(0, nfeat, CHUNK):
        df = pyogrio.read_dataframe(a.osm_shp, skip_features=s, max_features=min(CHUNK, nfeat - s), columns=[])
        for g in df.geometry.values:
            for p in polys(g):
                for h in p.interiors:
                    hp = Polygon(h)
                    if hp.area >= MIN_HOLE_DEG2:
                        holes.append(hp)
    hole_tree = shapely.STRtree(holes) if holes else None
    for h in holes:
        c = h.representative_point(); log(f"enclosed water: {c.x:.1f},{c.y:.1f} area {h.area:.1f} deg2")

    # ---- pass 2: coast segments -> units -> samples on disk
    files = {res: open(tmp / f"r{res}.bin", "wb") for res in a.res}
    nsamp = {res: 0 for res in a.res}
    polyline = np.zeros(NU); shore = np.zeros(NU); method_km = np.zeros(3)
    review = []
    ring_counter = 0
    sdt = np.dtype([("lon", "f8"), ("lat", "f8"), ("w", "f4"), ("u", "i2"), ("ring", "i4")])
    for s in range(0, nfeat, CHUNK):
        df = pyogrio.read_dataframe(a.osm_shp, skip_features=s, max_features=min(CHUNK, nfeat - s), columns=[])
        for g in df.geometry.values:
            for p in polys(g):
                rp = p.representative_point()
                if hole_tree is not None and len(hole_tree.query(rp, predicate="within")):
                    continue
                pcs = pieces(shapely.get_coordinates(p.exterior)); whole = len(pcs) == 1
                for r in pcs:
                    L = core.segment_lengths(r)
                    mid = (r[:-1] + r[1:]) / 2
                    d, u = nearest(mid[:, 0], mid[:, 1])
                    u = u.astype(np.int32); meth = np.zeros(len(u), dtype=np.int8)
                    far = d > NEAR_KM
                    if far.any():
                        if far.all() and len(r) > 50:
                            # island: one zone lookup for the whole ring (point of this piece)
                            px, py = (rp.x, rp.y) if whole else tuple(r[len(r) // 2])
                            zu = np.full(far.sum(), zone_unit(np.array([px]), np.array([py]))[0])
                        else:
                            zu = zone_unit(mid[far, 0], mid[far, 1])
                        un = u[far]
                        zu = np.where(zu == SCS, np.where(mid[far, 1] < SCS_SPLIT_LAT, uidx["SPRATLY"], uidx["PARACEL"]), zu)
                        zu = np.where(nozone[un], un, zu)
                        meth[far] = np.where(zu >= 0, 1, 2)
                        u[far] = np.where(zu >= 0, zu, un)
                        if far.all() and L.sum() > 5:
                            review.append({"lon": round(rp.x, 4), "lat": round(rp.y, 4), "coast_km": round(L.sum(), 2),
                                           "unit": ulist[np.bincount(u).argmax()], "dist_km": round(float(d.min()), 1),
                                           "via": "zone" if meth[0] == 1 else "nearest"})
                    polyline += np.bincount(u, weights=L, minlength=NU)
                    method_km += np.bincount(meth, weights=L, minlength=3)
                    for res in a.res:
                        lo, la, w, seg = core.resample(r, core.edge_km(res) / core.SAMPLES_PER_EDGE, L)
                        if len(lo) == 0:
                            continue
                        arr = np.empty(len(lo), dtype=sdt)
                        arr["lon"], arr["lat"], arr["w"], arr["u"], arr["ring"] = lo, la, w, u[seg], ring_counter
                        arr.tofile(files[res]); nsamp[res] += len(lo)
                    ring_counter += 1
        log(f"pass 2: {min(s + CHUNK, nfeat):,}/{nfeat:,} polygons, polyline {polyline.sum():,.0f} km, "
            f"samples r{max(a.res)} {nsamp[max(a.res)]:,}")
    for f in files.values():
        f.close()
    for h in holes:
        r = np.asarray(h.exterior.coords); L = core.segment_lengths(r); mid = (r[:-1] + r[1:]) / 2
        _, u = nearest(mid[:, 0], mid[:, 1]); shore += np.bincount(u, weights=L, minlength=NU)
    if review:
        pd.DataFrame(review).sort_values("coast_km", ascending=False).to_csv(out / "island_review.csv", index=False)
    log(f"assignment km: near Natural Earth {method_km[0]:,.0f}, by sea zone {method_km[1]:,.0f}, "
        f"nearest fallback {method_km[2]:,.0f}; enclosed shore {shore.sum():,.0f}")

    # ---- pass 3: cells per resolution and grid placement
    rng = np.random.default_rng(a.seed)
    rots = [np.eye(3)] + [core.rotation(rng) for _ in range(a.rot - 1)]
    result, world = {}, {}
    BLOCK = 4_000_000
    for res in a.res:
        mm = np.memmap(tmp / f"r{res}.bin", dtype=sdt, mode="r")
        km = np.zeros((len(rots), NU)); cs = np.zeros((len(rots), NU)); wk = np.zeros(len(rots))
        for k, R in enumerate(rots):
            agg = []
            for b in range(0, len(mm), BLOCK):
                blk = np.array(mm[b:b + BLOCK])
                rl, ra = core.rotate(blk["lon"], blk["lat"], R)
                cells = core.cells_refined(ra, rl, blk["ring"], res)
                agg.append(pd.DataFrame({"c": cells, "u": blk["u"], "w": blk["w"].astype("f8")})
                           .groupby(["c", "u"], sort=False).w.sum())
            cu = pd.concat(agg).groupby(level=[0, 1]).sum().reset_index()
            tot = cu.groupby("c").w.transform("sum")
            uc = cu.c.unique()
            area = pd.Series(np.fromiter((core.h3i.cell_area(int(x), unit="km^2") for x in uc), float, len(uc)), index=uc)
            pck = core.K_HEX * np.sqrt(area)
            share = (cu.w / tot).values
            km[k] = np.bincount(cu.u, weights=share * pck.loc[cu.c].values, minlength=NU)
            cs[k] = np.bincount(cu.u, weights=share, minlength=NU)
            wk[k] = pck.sum()
        result[res] = (km, cs); world[res] = wk
        log(f"res {res}: {len(mm):,} samples, world {wk.mean():,.0f} km (se {wk.std(ddof=1)/math.sqrt(len(wk)):,.0f})")
        del mm

    # ---- outputs (same format as compute.py)
    n = len(rots)
    U = pd.DataFrame({"unit": ulist, "name": units.name, "counted_in": units.counted_in,
                      "polyline_km": polyline.round(1), "enclosed_shore_km": shore.round(1)})
    for res in a.res:
        km, cs = result[res]
        U[f"km_r{res}"] = km.mean(axis=0).round(1)
        U[f"km_r{res}_se"] = (km.std(ddof=1, axis=0) / math.sqrt(n)).round(2)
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
    json.dump({"source": "OpenStreetMap land polygons (complete, EPSG:4326), osmdata.openstreetmap.de",
               "osm_file": str(a.osm_shp), "units": "Natural Earth 10m map units + disputed areas",
               "zones": "Marine Regions EEZ-land union v4 (2024-10-10)", "res": a.res, "rotations": n,
               "seed": a.seed, "near_km": NEAR_KM, "samples_per_edge": core.SAMPLES_PER_EDGE, "stride": core.STRIDE, "samples": nsamp, "polyline_world_km": float(polyline.sum()),
               "assignment_km": {"near_unit": method_km[0], "sea_zone": method_km[1], "nearest_fallback": method_km[2]},
               "limit": a.limit, "runtime_s": round(time.time() - t0)}, open(out / "run.json", "w"), indent=1)
    print(W.to_string(index=False)); log("done")


if __name__ == "__main__":
    main()
