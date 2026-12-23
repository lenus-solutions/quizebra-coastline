"""Bootstrap confidence intervals for the rank correlations of Table 3 (review 2026-12-23).

usage: py -I bootstrap_ci.py <run_dir> <wri_parsed.csv>
Writes <run_dir>/validation_ci.json.
All three comparisons are computed on ONE common set of countries (coastal in all three sources, like-for-like
adjustments as in validate.py), and resampled together (paired bootstrap over countries), so the difference
"ours vs source" minus "Factbook vs WRI" gets its own interval.
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

run = Path(sys.argv[1]); wri_path = Path(sys.argv[2])
B, SEED, RES = 10000, 20261223, 6
C = pd.read_csv(run / "countries.csv").set_index("iso3")
U = pd.read_csv(run / "units.csv").set_index("unit")
W = pd.read_csv(wri_path)
wri = W[W.iso3.notna() & W.wri_km.notna()].set_index("iso3").wri_km
fb = C.factbook_km

# like-for-like, as validate.py
o_fb = C[f"km_r{RES}"].copy()
o_fb["NOR"] = U.loc["NOR", f"km_r{RES}"]
o_fb["MAR"] = U.loc["MAR", f"km_r{RES}"] + U.loc["ESH", f"km_r{RES}"]
o_fb["NLD"] = U.loc["NLD", f"km_r{RES}"]
o_wri = C[f"km_r{RES}"].copy()
for iso in ("IRN", "RUS"):
    o_wri[iso] += C.loc[iso, "enclosed_shore_km"] * C.loc[iso, f"km_r{RES}"] / C.loc[iso, "polyline_km"]
o_wri = o_wri.drop(["KAZ", "AZE", "TKM"])

idx = o_fb.index.intersection(o_wri.index).intersection(fb.index).intersection(wri.index)
df = pd.DataFrame({"ofb": o_fb[idx], "owri": o_wri[idx], "fb": fb[idx], "wri": wri[idx]}).astype(float)
df = df[(df > 0).all(axis=1)]
n = len(df)

def rho(a, b):
    return stats.spearmanr(a, b).statistic

pairs = {"ours_vs_wri": ("owri", "wri"), "ours_vs_factbook": ("ofb", "fb"), "factbook_vs_wri": ("fb", "wri")}
point = {k: float(rho(df[a], df[b])) for k, (a, b) in pairs.items()}
rng = np.random.default_rng(SEED)
X = df.to_numpy(); col = {c: i for i, c in enumerate(df.columns)}
boot = {k: np.empty(B) for k in pairs}
for i in range(B):
    s = X[rng.integers(0, n, n)]
    for k, (a, b) in pairs.items():
        boot[k][i] = rho(s[:, col[a]], s[:, col[b]])
ci = lambda v: [round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)]
out = {"n_common": n, "grid_res": RES, "bootstrap": B, "seed": SEED,
       "spearman": {k: round(v, 3) for k, v in point.items()},
       "ci95": {k: ci(boot[k]) for k in pairs},
       "diff_vs_factbook_wri": {k: {"diff": round(point[k] - point["factbook_vs_wri"], 3),
                                    "ci95": ci(boot[k] - boot["factbook_vs_wri"])} for k in ("ours_vs_wri", "ours_vs_factbook")}}
top = lambda v: set(v.sort_values(ascending=False).index[:20])
out["top20_overlap"] = {k: len(top(df[a]) & top(df[b])) for k, (a, b) in pairs.items()}
# size-free check (coastline / sqrt(area)) on the same common countries, as validate.py does per pair
import csv
sys.path.insert(0, str(Path(__file__).parent)); import core  # noqa: E402
area = {r["iso3"]: float(r["value"]) for r in csv.DictReader(open(core.inputs_dir() / "values.csv", encoding="utf-8")) if r["metric_id"] == "area_km2"}
sq = np.sqrt([area[i] for i in df.index])
out["size_free"] = {k: round(float(rho(df[a] / sq, df[b] / sq)), 3) for k, (a, b) in pairs.items()}
json.dump(out, open(run / "validation_ci.json", "w"), indent=1)
print(json.dumps(out, indent=1))
