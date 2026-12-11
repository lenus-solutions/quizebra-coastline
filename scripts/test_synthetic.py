"""Synthetic checks of the coastline index on curves of known length.

1. Great-circle lines (3,000 km): index / true length should be about 1.00 at every resolution.
2. A circle of radius 500 km: same.
3. A Koch curve (fractal dimension log4/log3 = 1.2619): log(index) against log(ruler)
   should have slope 1 - D = -0.262.
usage: py -I test_synthetic.py [--rot 10]
"""
import argparse, math, sys
from pathlib import Path
import numpy as np
from pyproj import Proj

sys.path.insert(0, str(Path(__file__).parent))
import core

RES = [4, 5, 6, 7]


def run(curve, rot, seed=1):
    rng = np.random.default_rng(seed)
    L = core.segment_lengths(curve)
    out = {}
    for res in RES:
        lo, la, w, _ = core.resample(curve, core.edge_km(res) / core.SAMPLES_PER_EDGE, L)
        z = np.zeros(len(lo), dtype=np.int64)
        vals = [core.index_km(lo, la, w, z, z, res, core.rotation(rng), 1)[0][0] for _ in range(rot)]
        out[res] = (np.mean(vals), np.std(vals, ddof=1) / math.sqrt(rot))
    return L.sum(), out


def great_circle(rng, length_km=3000):
    lon0, lat0 = rng.uniform(-180, 180), math.degrees(math.asin(rng.uniform(-0.9, 0.9)))
    az = rng.uniform(0, 360)
    pts = core.GEOD.fwd_intermediate(lon0, lat0, az, npts=3001, del_s=length_km * 1000 / 3000, initial_idx=0, terminus_idx=0)
    return np.column_stack([pts.lons, pts.lats])


def circle(lon0=10, lat0=45, r_km=500, n=7200):
    az = np.linspace(0, 360, n + 1)
    lons, lats, _ = core.GEOD.fwd(np.full(n + 1, lon0), np.full(n + 1, lat0), az, np.full(n + 1, r_km * 1000))
    return np.column_stack([lons, lats])


def koch(level=7, size_km=3000, lon0=20, lat0=10):
    p = np.array([[0.0, 0.0], [size_km, 0.0]])
    for _ in range(level):
        a, b = p[:-1], p[1:]
        d = (b - a) / 3
        rot = np.column_stack([d[:, 0] * 0.5 - d[:, 1] * math.sqrt(3) / 2, d[:, 0] * math.sqrt(3) / 2 + d[:, 1] * 0.5])
        q = np.empty((len(a) * 4 + 1, 2))
        q[0:-1:4] = a; q[1::4] = a + d; q[2::4] = a + d + rot; q[3::4] = a + 2 * d; q[-1] = b[-1]
        p = q
    p -= p.mean(axis=0)
    pr = Proj(proj="aeqd", lon_0=lon0, lat_0=lat0, ellps="WGS84")
    lon, lat = pr(p[:, 0] * 1000, p[:, 1] * 1000, inverse=True)
    return np.column_stack([lon, lat])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--rot", type=int, default=10); ap.add_argument("--json", default=""); a = ap.parse_args()
    rep = {"rotations": a.rot}
    rng = np.random.default_rng(7)
    print("res ruler_km | lines: index/true (mean of 5 lines) | circle: index/true")
    lines = [run(great_circle(rng), a.rot, seed=i) for i in range(5)]
    true_c, circ = run(circle(), a.rot)
    for res in RES:
        r_line = np.mean([o[res][0] / t for t, o in lines])
        print(f"{res}   {core.ruler_km(res):6.2f} | {r_line:.3f} | {circ[res][0] / true_c:.3f} (se {circ[res][1] / true_c:.3f})")
        rep[f"r{res}"] = {"ruler_km": round(core.ruler_km(res), 2), "lines_ratio": round(float(r_line), 3), "circle_ratio": round(float(circ[res][0] / true_c), 3)}
    true_k, kv = run(koch(), a.rot)
    x = np.log([core.ruler_km(r) for r in RES[:3]]); y = np.log([kv[r][0] for r in RES[:3]])
    slope = np.polyfit(x, y, 1)[0]
    print(f"Koch level 7, true polyline {true_k:,.0f} km: " + ", ".join(f"r{r} {kv[r][0]:,.0f}" for r in RES))
    print(f"Koch slope res 4-6: {slope:.3f} (expected {1 - math.log(4) / math.log(3):.3f}), dimension {1 - slope:.3f}")
    rep["koch"] = {"dimension_measured": round(float(1 - slope), 3), "dimension_true": round(math.log(4) / math.log(3), 4)}
    if a.json:
        import json; json.dump(rep, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
