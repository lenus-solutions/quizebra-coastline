"""Convergent validity of the coastline index against the CIA World Factbook and WRI.

usage: py -I validate.py <run_dir> <wri_parsed.csv>
Writes <run_dir>/validation.json and prints a summary.
Like-for-like adjustments (decided definitions differ from the sources):
- Factbook: Norway without Svalbard/Jan Mayen, Morocco with Western Sahara, Netherlands
  without the Caribbean Netherlands (as the Factbook counts them).
- WRI counts the Caspian shore as coast: Kazakhstan, Azerbaijan and Turkmenistan are left
  out of the WRI comparison, and Iran and Russia get our enclosed shore added (scaled by
  their own index/polyline ratio).
Landlocked countries are left out of all correlations (ties at 0 inflate them) and are
checked separately as a classification.
"""
import csv, json, math, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

run = Path(sys.argv[1]); wri_path = Path(sys.argv[2])
sys.path.insert(0, str(Path(__file__).parent)); import core  # noqa: E402
CM = core.inputs_dir()
C = pd.read_csv(run / "countries.csv").set_index("iso3")
U = pd.read_csv(run / "units.csv").set_index("unit")
RES = sorted(int(c[4:]) for c in C.columns if c.startswith("km_r") and not c.endswith("_se"))
area = {r["iso3"]: float(r["value"]) for r in csv.DictReader(open(CM / "values.csv", encoding="utf-8")) if r["metric_id"] == "area_km2"}
W = pd.read_csv(wri_path)
wri = W[W.iso3.notna() & W.wri_km.notna()].set_index("iso3").wri_km


def ours_like_factbook(res):
    s = C[f"km_r{res}"].copy()
    s["NOR"] = U.loc["NOR", f"km_r{res}"]
    s["MAR"] = U.loc["MAR", f"km_r{res}"] + U.loc["ESH", f"km_r{res}"]
    s["NLD"] = U.loc["NLD", f"km_r{res}"]
    return s


def ours_like_wri(res):
    s = C[f"km_r{res}"].copy()
    for iso in ("IRN", "RUS"):
        ratio = C.loc[iso, f"km_r{res}"] / C.loc[iso, "polyline_km"]
        s[iso] += C.loc[iso, "enclosed_shore_km"] * ratio
    return s.drop(["KAZ", "AZE", "TKM"])


def compare(a, b):
    idx = a.index.intersection(b.index)
    x, y = a[idx].astype(float), b[idx].astype(float)
    m = (x > 0) & (y > 0)
    x, y = x[m], y[m]
    lr = np.log10(x / y)
    top = lambda s: set(s.sort_values(ascending=False).index[:20])
    return {"n": int(len(x)),
            "spearman": round(float(stats.spearmanr(x, y).statistic), 3),
            "kendall": round(float(stats.kendalltau(x, y).statistic), 3),
            "pearson_log10": round(float(stats.pearsonr(np.log10(x), np.log10(y)).statistic), 3),
            "median_ratio": round(float(10 ** np.median(lr)), 3),
            "ratio_iqr": [round(float(10 ** np.percentile(lr, 25)), 3), round(float(10 ** np.percentile(lr, 75)), 3)],
            "sd_log10_ratio": round(float(lr.std(ddof=1)), 3),
            "top20_overlap": len(top(x) & top(y)),
            "size_free_spearman": round(float(stats.spearmanr(x / np.sqrt([area[i] for i in x.index]),
                                                        y / np.sqrt([area[i] for i in y.index])).statistic), 3),
            "largest_above": [(i, round(float(10 ** v), 2)) for i, v in lr.sort_values(ascending=False).head(10).items()],
            "largest_below": [(i, round(float(10 ** v), 2)) for i, v in lr.sort_values().head(10).items()]}


fb = C.factbook_km
out = {"resolutions": RES, "factbook_vs_wri": compare(fb, wri)}
# landlocked classification
zero_ours = set(C.index[C[f"km_r{RES[-1]}"] == 0]); zero_fb = set(C.index[fb == 0])
out["landlocked"] = {"ours_zero": len(zero_ours), "factbook_zero": len(zero_fb),
                     "zero_only_ours": sorted(zero_ours - zero_fb), "zero_only_factbook": sorted(zero_fb - zero_ours)}
for res in RES:
    out[f"r{res}"] = {"vs_factbook": compare(ours_like_factbook(res), fb), "vs_wri": compare(ours_like_wri(res), wri)}
out["polyline_vs_factbook"] = compare(C.polyline_km, fb)

# scaling slope per country (log km vs log ruler over all resolutions) vs log(WRI / ours at the finest res)
sys.path.insert(0, str(Path(__file__).parent)); import core  # noqa: E402
rul = np.log([core.ruler_km(r) for r in RES])
fine = ours_like_wri(RES[-1])
sl, rat = [], []
for iso in fine.index.intersection(wri.index):
    v = np.array([C.loc[iso, f"km_r{r}"] for r in RES])
    if (v > 0).all() and wri[iso] > 0 and C.loc[iso, f"km_r{RES[-1]}"] > 200:
        sl.append(np.polyfit(rul, np.log(v), 1)[0]); rat.append(math.log(wri[iso] / fine[iso]))
out["scaling_check"] = {"n": len(sl), "spearman_slope_vs_log_wri_ratio": round(float(stats.spearmanr(sl, rat).statistic), 3),
                        "note": "steeper (more negative) slope should go with a larger WRI/ours ratio: expect a negative correlation"}
json.dump(out, open(run / "validation.json", "w"), indent=1)

print("Factbook vs WRI (yardstick):", {k: v for k, v in out["factbook_vs_wri"].items() if not k.startswith("largest")})
for res in RES:
    for k in ("vs_factbook", "vs_wri"):
        d = out[f"r{res}"][k]
        print(f"res {res} {k:12s} n={d['n']} spearman {d['spearman']} kendall {d['kendall']} pearson_log {d['pearson_log10']} "
              f"median ratio {d['median_ratio']} iqr {d['ratio_iqr']} top20 {d['top20_overlap']} size-free {d['size_free_spearman']}")
print("polyline vs factbook:", {k: v for k, v in out["polyline_vs_factbook"].items() if not k.startswith("largest")})
print("landlocked:", out["landlocked"])
print("scaling check:", out["scaling_check"])
r = out[f"r{6 if 6 in RES else RES[-1]}"]["vs_factbook"]
print("largest above Factbook:", r["largest_above"]); print("largest below Factbook:", r["largest_below"])
