"""External check against NOAA, per US state.

NOAA publishes two lengths per state at stated scales:
- general coastline (1975): the general outline of the seacoast, sounds and bays included only
  up to a point (NOAA's definition; the exact measuring unit was not verified)
- tidal shoreline: large-scale charts, into sounds, bays and rivers up to the head of
  tidewater or a width of 100 feet
So the coarse grid should track the general coastline and the fine grid the tidal shoreline.
The USA coast samples of the OSM run are split into states (nearest coastal-state boundary,
Natural Earth admin-1) and counted with the same method (core.index_km).
usage: py -I us_states.py <run_dir> <ne_dir> <noaa_states.csv> [--rot 20]
"""
import argparse, json, math, sys
from pathlib import Path
import geopandas as gpd
import numpy as np
import pandas as pd
from scipy import stats
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
import core
from compute_osm import polys

MI = 1.609344
# left out of the comparison (review 2026-12-11): the inputs are not what the method says
EXCLUDE = {"New York": "NOAA's shoreline figure for New York includes Great Lakes shore",
           "Connecticut": "the general coastline in the source table is not from NOAA's 1975 publication"}
sdt = np.dtype([("lon", "f8"), ("lat", "f8"), ("w", "f4"), ("u", "i2"), ("ring", "i4")])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir"); ap.add_argument("ne_dir"); ap.add_argument("noaa")
    ap.add_argument("--rot", type=int, default=20); ap.add_argument("--seed", type=int, default=20261211)
    a = ap.parse_args()
    run = Path(a.run_dir)
    noaa = pd.read_csv(a.noaa)
    noaa = noaa[noaa.general_coastline_mi.notna() & ~noaa.state.isin(list(EXCLUDE))].copy()
    states = list(noaa.state)
    adm1 = gpd.read_file(f"zip://{a.ne_dir}/ne_10m_admin_1_states_provinces.zip")
    # every US state takes part in the assignment (fix 2026-12-23: with only the compared states in the tree, the coast
    # of the excluded New York and Connecticut went to New Jersey and Rhode Island); the exclusion applies to the comparison only
    adm1 = adm1[adm1.adm0_a3 == "USA"]
    names = list(adm1.name)
    assert set(states) <= set(names), set(states) - set(names)
    pick = [names.index(x) for x in states]
    bx, bs = [], []
    for i, (name, g) in enumerate(zip(adm1.name, adm1.geometry)):
        for p in polys(g):
            for r in [p.exterior, *p.interiors]:
                lo, la, _, _ = core.resample(np.asarray(r.coords), 0.5)
                bx.append(core.to_xyz(lo, la)); bs.append(np.full(len(lo), names.index(name)))
    tree = cKDTree(np.concatenate(bx)); bs = np.concatenate(bs)

    units = pd.read_csv(run / "units.csv")
    usa = int(np.flatnonzero(units.unit.values == "USA")[0])
    res_list = sorted(int(f.stem[1:]) for f in (run / "samples").glob("r*.bin"))
    rng = np.random.default_rng(a.seed)
    rots = [np.eye(3)] + [core.rotation(rng) for _ in range(a.rot - 1)]
    out = noaa[["state", "general_coastline_mi", "tidal_shoreline_mi"]].copy()
    out["noaa_general_km"] = (out.general_coastline_mi * MI).round(0)
    out["noaa_tidal_km"] = (out.tidal_shoreline_mi * MI).round(0)
    for res in res_list:
        mm = np.memmap(run / "samples" / f"r{res}.bin", dtype=sdt, mode="r")
        sel = np.flatnonzero(mm["u"] == usa)
        s = np.array(mm[sel]); del mm
        _, k = tree.query(core.to_xyz(s["lon"], s["lat"]))
        st = bs[k].astype(np.int64)
        km = np.mean([core.index_km(s["lon"], s["lat"], s["w"].astype("f8"), st, s["ring"], res, R, len(names))[0]
                      for R in rots], axis=0)[pick]
        out[f"km_r{res}"] = km.round(0)
        if res == res_list[0]:
            out["polyline_km"] = np.bincount(st, weights=s["w"], minlength=len(names))[pick].round(0)
        print(f"res {res}: {len(s):,} USA samples", flush=True)
    out.to_csv(run / "us_states_vs_noaa.csv", index=False)
    summ = {}
    for res in res_list:
        c = f"km_r{res}"
        summ[c] = {"spearman_vs_general": round(float(stats.spearmanr(out[c], out.noaa_general_km).statistic), 3),
                   "spearman_vs_tidal": round(float(stats.spearmanr(out[c], out.noaa_tidal_km).statistic), 3),
                   "sum_km": float(out[c].sum())}
    summ["polyline"] = {"spearman_vs_general": round(float(stats.spearmanr(out.polyline_km, out.noaa_general_km).statistic), 3),
                        "spearman_vs_tidal": round(float(stats.spearmanr(out.polyline_km, out.noaa_tidal_km).statistic), 3),
                        "sum_km": float(out.polyline_km.sum())}
    summ["noaa_sum_general_km"] = float(out.noaa_general_km.sum()); summ["noaa_sum_tidal_km"] = float(out.noaa_tidal_km.sum())
    summ["excluded"] = EXCLUDE; summ["n_states"] = len(out)
    summ["spearman_general_vs_tidal"] = round(float(stats.spearmanr(out.noaa_general_km, out.noaa_tidal_km).statistic), 3)
    json.dump(summ, open(run / "us_states_vs_noaa.json", "w"), indent=1)
    print(out.to_string(index=False)); print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
