"""Builds quizebra.com/geography/coastline/ (page, figures, downloads) from the run outputs.
Every number on the page and in the files comes from here; edit this script, never the output.

usage: py -I build_page.py <run_dir> <site_dir> [--published YYYY-MM-DD]
  run_dir  quizebra_data/coastline/out/osm_2026-12-11
  site_dir 11_website_geogquiz/geoquiz/coastline
"""
import argparse, csv, html, json, math, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import core

ROOT = Path(__file__).resolve().parents[1]
CM = core.inputs_dir()
VERSION = "1.0.1"
DATA_DATE = "2026-12-11"            # OSM snapshot (osmdata.openstreetmap.de, 02:02 UTC)
DATA_DATE_TEXT = "December 11, 2026"
URL = "https://quizebra.com/geography/coastline/"
NE_DIR = WRI_CSV = None   # set from the command line in main()
REPO = "https://github.com/lenus-solutions/quizebra-coastline"
DOI = "10.5281/zenodo.25101261"      # Zenodo concept DOI: always resolves to the latest version (v1.0 alone is ...262)
GRIDS = [(6, "5km", "5 km"), (7, "2km", "2 km"), (5, "13km", "13 km"), (4, "35km", "35 km")]   # headline first
FACTBOOK_WORLD = 356000              # CIA World Factbook, World entry, coastline
WRI_WORLD = 1634701                  # WRI EarthTrends world total, as listed by Wikipedia
WRI_MISSING = ["KNA", "MCO", "MNE", "NRU", "PLW", "PSE", "TLS", "TUV"]

STATUS_NOTES = {
    "CRIMEA": ("disputed", "Administered by Russia since 2014; counted in Ukraine as in UN General Assembly resolution 68/262."),
    "SOMALILAND": ("disputed", "Self-declared state; counted in Somalia, as by the UN."),
    "NCYPRUS": ("disputed", "Recognized only by Turkey; counted in Cyprus, as by the UN."),
    "CYPBUFFER": ("disputed", "UN buffer zone; counted in Cyprus."),
    "BAIKONUR": ("leased", "Kazakh territory leased to Russia; counted in Kazakhstan."),
    "GUANTANAMO": ("leased", "Cuban territory leased to the United States; counted in Cuba."),
    "ESH": ("disputed", "Non-self-governing territory (UN); counted in no country."),
    "PARACEL": ("disputed", "Administered by China, claimed by Vietnam and Taiwan; counted in no country."),
    "SPRATLY": ("disputed", "Claimed in whole or part by China, Taiwan, Vietnam, the Philippines, Malaysia and Brunei; counted in no country."),
    "SCARBOROUGH": ("disputed", "Claimed by China, Taiwan and the Philippines; counted in no country."),
    "SERRANILLA": ("disputed", "Administered by Colombia, claimed by others; counted in no country."),
    "BAJONUEVO": ("disputed", "Administered by Colombia, claimed by others; counted in no country."),
    "BIRTAWIL": ("unclaimed", "Claimed by neither Egypt nor Sudan; landlocked."),
    "BRAZILIANI": ("disputed", "River island claimed by Uruguay; landlocked."),
    "PATAGONIA_ICE": ("disputed", "Border section between Argentina and Chile not demarcated; counted in no country."),
    "SIACHEN": ("disputed", "Glacier contested by India and Pakistan; landlocked."),
    "ATA": ("antarctica", "Antarctica; coast at the ice shelf edge as mapped in OpenStreetMap; counted in no country."),
    "IOT": ("territory", "Chagos Archipelago; the UK-Mauritius treaty of 2025 is not in force (as of December 2026); counted in no country."),
    "SJM": ("integral part", "Svalbard and Jan Mayen; counted in Norway, as in Norway's own statistics."),
    "ALA": ("integral part", "Autonomous region of Finland; counted in Finland."),
    "BES": ("integral part", "Bonaire, Sint Eustatius and Saba, special municipalities of the Netherlands; counted in the Netherlands."),
}
for u in ("GUF", "MTQ", "GLP", "REU", "MYT"):
    STATUS_NOTES[u] = ("integral part", "Overseas region of France; counted in France.")


NAME_FIX = {"ATF": "French Southern and Antarctic Lands", "COK": "Cook Islands", "CYM": "Cayman Islands",
            "FLK": "Falkland Islands", "FRO": "Faroe Islands", "HMD": "Heard Island and McDonald Islands",
            "IOT": "British Indian Ocean Territory", "MAC": "Macau", "MAF": "Saint Martin (France)",
            "MNP": "Northern Mariana Islands", "PCN": "Pitcairn Islands", "PYF": "French Polynesia",
            "SGS": "South Georgia and the South Sandwich Islands", "SPM": "Saint Pierre and Miquelon",
            "TCA": "Turks and Caicos Islands", "VGB": "British Virgin Islands", "VIR": "US Virgin Islands",
            "WLF": "Wallis and Futuna", "BLM": "Saint Barthélemy", "SXM": "Sint Maarten", "ALA": "Åland Islands",
            "REU": "Réunion"}
SOV_FIX = {"United States of America": "United States"}


def fmt(x):
    return f"{int(round(x)):,}"


def esc(s):
    return html.escape(str(s), quote=True)


def load(run):
    C = pd.read_csv(run / "countries.csv")
    U = pd.read_csv(run / "units.csv")
    W = pd.read_csv(run / "world.csv")
    V = json.load(open(run / "validation.json"))
    N = json.load(open(run / "us_states_vs_noaa.json"))
    S = json.load(open(run.parent / "synthetic.json"))
    G = json.load(open(run.parent / "fig_grid.json"))
    R = json.load(open(run / "run.json"))
    iso2 = {r["iso3"]: r["iso2"] for r in csv.DictReader(open(CM / "countries.csv", encoding="utf-8"))}
    return C, U, W, V, N, S, G, R, iso2


# ---------------------------------------------------------------- downloads
def write_downloads(C, U, W, R, iso2, site):
    c = pd.DataFrame({"iso3": C.iso3, "iso2": C.iso3.map(iso2), "country": C.name})
    for res, key, _ in GRIDS:
        c[f"coastline_km_{key}"] = C[f"km_r{res}"].round(0).astype(int)
    for res, key, _ in GRIDS:
        c[f"uncertainty_km_{key}"] = C[f"km_r{res}_se"].round(1)
    c["osm_line_km"] = C.polyline_km.round(0).astype(int)
    c["caspian_shore_km"] = C.enclosed_shore_km.round(0).astype(int)
    c["landlocked"] = C.km_r6.eq(0)
    c["areas_included"] = C.units
    c = c.sort_values(["coastline_km_5km", "country"], ascending=[False, True]).reset_index(drop=True)
    c.insert(0, "rank_5km", c.coastline_km_5km.rank(ascending=False, method="min").astype(int))

    import units as unitsmod
    ne = unitsmod.load_units(NE_DIR,
                             {r["iso3"]: r["name"] for r in csv.DictReader(open(CM / "countries.csv", encoding="utf-8"))}).set_index("unit")
    cname = dict(zip(C.iso3, C.name))
    u = pd.DataFrame({"area_id": U.unit, "name": [NAME_FIX.get(a, n) for a, n in zip(U.unit, U.name)],
                      "counted_in": U.counted_in.fillna("")})
    u["status"] = [("country" if a == ci else STATUS_NOTES.get(a, ("integral part" if ci else "territory", ""))[0])
                   for a, ci in zip(u.area_id, u.counted_in)]
    parts = u[u.counted_in.ne("") & u.counted_in.ne(u.area_id)].groupby("counted_in").name.apply(list).to_dict()
    def note(a, ci):
        if a in STATUS_NOTES:
            return STATUS_NOTES[a][1]
        if a == ci and a in parts:
            return "This row is the country without " + ", ".join(parts[a]) + " (own rows); the country total is in the countries file."
        return ""
    u["note"] = [note(a, ci) for a, ci in zip(u.area_id, u.counted_in)]
    def sovereign(a, ci, st):
        if ci:
            return cname[ci]
        if st in ("disputed", "unclaimed", "antarctica"):
            return ""
        n = ne.loc[a, "sovereignty_ne"] if a in ne.index else ""
        return SOV_FIX.get(n, n)
    u["sovereign"] = [sovereign(a, ci, st) for a, ci, st in zip(u.area_id, u.counted_in, u.status)]
    iso_of = {v: k for k, v in cname.items()}
    missing_sov = sorted({x for x in u.sovereign if x and x not in iso_of})
    assert not missing_sov, f"sovereign names without iso3: {missing_sov}"
    u["sovereign_iso3"] = [iso_of.get(x, "") for x in u.sovereign]
    u = u[["area_id", "name", "status", "counted_in", "sovereign", "sovereign_iso3", "note"]]
    for res, key, _ in GRIDS:
        u[f"coastline_km_{key}"] = U[f"km_r{res}"].round(0).astype(int)
    for res, key, _ in GRIDS:
        u[f"uncertainty_km_{key}"] = U[f"km_r{res}_se"].round(1)
    u["osm_line_km"] = U.polyline_km.round(0).astype(int)
    u["caspian_shore_km"] = U.enclosed_shore_km.round(0).astype(int)
    u = u.sort_values(["coastline_km_5km", "name"], ascending=[False, True]).reset_index(drop=True)

    w = pd.DataFrame([{"grid": lab, "h3_resolution": res, "cell_length_km": round(core.ruler_km(res), 2),
                       "world_coastline_km": int(W.set_index("res").loc[res, "world_km"]),
                       "uncertainty_km": float(W.set_index("res").loc[res, "world_km_se"])} for res, key, lab in GRIDS])
    w = w.sort_values("cell_length_km", ascending=False)

    cols = [
        ("rank_5km", "Rank by coastline length on the 5 km grid (ties share a rank)."),
        ("iso3 / iso2", "ISO 3166-1 codes (XKX for Kosovo)."),
        ("area_id", "Areas file: ISO 3166-1 alpha-3 code, or a name for areas without one (CRIMEA, PARACEL, SPRATLY ...)."),
        ("status", "Areas file: country, integral part, territory, disputed, leased, unclaimed or antarctica."),
        ("counted_in", "Areas file: the country (iso3) an area is counted in; empty = counted in none of the 197 countries."),
        ("sovereign", "Areas file: the state an area belongs to (for territories such as Greenland: Denmark); empty for disputed and unclaimed areas and Antarctica."),
        ("sovereign_iso3", "Areas file: ISO 3166-1 alpha-3 code of the sovereign state."),
        ("note", "Areas file: how an area is counted, and for countries with separately listed parts which parts are left out of that row."),
        ("coastline_km_5km", "Coastline in km measured on the H3 grid of resolution 6 (average cell length 5.07 km). The headline value."),
        ("coastline_km_2km / 13km / 35km", "The same on H3 resolution 7, 5 and 4 (average cell length 1.92, 13.42 and 35.51 km)."),
        ("uncertainty_km_*", "Standard error of the mean over 20 random placements of the grid. Covers grid placement only, not map errors."),
        ("osm_line_km", "Length of the OpenStreetMap coastline line itself, at full map detail (no grid)."),
        ("caspian_shore_km", "Shore of the Caspian Sea (OpenStreetMap line length). Not counted as coastline."),
        ("landlocked", "true if the country has no coast on the world ocean (written True/False in the CSV files)."),
        ("areas_included", "Countries file: the areas (area_id) summed into the country."),
        ("note on rounding", "Values are rounded to whole km; sums of rounded rows can differ from the totals by a few km."),
        ("note on encoding", "The CSV files are UTF-8 with a byte order mark, so Excel shows accented names correctly."),
        ("note on iso2", "Namibia's code is NA; some tools read it as a missing value (in pandas use keep_default_na=False)."),
    ]
    meta = {
        "title": "Coastline length of every country",
        "publisher": "Quizebra (quizebra.com)", "url": URL, "version": VERSION, "data_date": DATA_DATE,
        "method": "H3 box counting: a global hexagon grid (resolutions 4 to 7) laid over the OpenStreetMap coastline; every cell the coast passes through counts as 0.844 x sqrt(cell area); 4 grid sizes; mean of 20 random grid placements.",
        "coast_definition": "Edge of the land (OpenStreetMap land polygons, mean high water springs) toward sea connected to the world ocean. The Caspian Sea is not sea. Antarctica at the ice shelf edge.",
        "sources": ["OpenStreetMap land polygons, osmdata.openstreetmap.de, snapshot " + DATA_DATE + " (ODbL, (c) OpenStreetMap contributors)",
                    "Natural Earth 1:10m admin-0 map units and disputed areas (public domain)",
                    "Flanders Marine Institute (2024). Union of the ESRI Country shapefile and the Exclusive Economic Zones (version 4). https://doi.org/10.14284/698 (CC BY 4.0; used to assign islands, not redistributed)"],
        "license": "Open Database License (ODbL) 1.0, https://opendatacommons.org/licenses/odbl/1-0/",
        "attribution": "Quizebra (quizebra.com), contains data (c) OpenStreetMap contributors",
        "cite": f"Quizebra (2026). Coastline length of every country, version {VERSION}. " + (f"https://doi.org/{DOI}" if DOI else URL),
        "code": REPO,
        "columns": {k: v for k, v in cols},
    }

    site.mkdir(parents=True, exist_ok=True)
    files = {}
    p = site / "quizebra-coastline-countries.csv"; c.to_csv(p, index=False, encoding="utf-8-sig"); files["countries_csv"] = p
    p = site / "quizebra-coastline-areas.csv"; u.to_csv(p, index=False, encoding="utf-8-sig"); files["areas_csv"] = p
    p = site / "quizebra-coastline-world.csv"; w.to_csv(p, index=False, encoding="utf-8-sig"); files["world_csv"] = p
    p = site / "quizebra-coastline.json"
    json.dump({"metadata": meta, "world": w.to_dict("records"), "countries": json.loads(c.to_json(orient="records")),
               "areas": json.loads(u.to_json(orient="records"))}, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    files["json"] = p

    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook(); ws = wb.active; ws.title = "README"
    rows = [("Coastline length of every country", ""), ("Version", VERSION), ("Data date", DATA_DATE), ("Page", URL),
            ("Method", meta["method"]), ("Coast", meta["coast_definition"]), ("License", meta["license"]),
            ("Attribution", meta["attribution"]), ("How to cite", meta["cite"]), ("", ""), ("Sources", "")]
    rows += [("", s) for s in meta["sources"]] + [("", ""), ("Column", "Meaning")] + cols
    for r in rows:
        ws.append(list(r))
    ws["A1"].font = Font(name="Arial", bold=True, size=13)
    for row in ws.iter_rows():
        for cell in row:
            if cell.coordinate != "A1":
                cell.font = Font(name="Arial", bold=cell.column == 1)
    ws.column_dimensions["A"].width = 30; ws.column_dimensions["B"].width = 120
    for name, df in (("Countries", c), ("Areas", u), ("World", w)):
        sh = wb.create_sheet(name)
        sh.append(list(df.columns))
        for rec in df.itertuples(index=False):
            sh.append([None if (isinstance(v, float) and math.isnan(v)) else (bool(v) if isinstance(v, (np.bool_,)) else v) for v in rec])
        for cell in sh[1]:
            cell.font = Font(name="Arial", bold=True)
        for row in sh.iter_rows(min_row=2):
            for cell in row:
                cell.font = Font(name="Arial")
        sh.freeze_panes = "A2"
        for col in sh.columns:
            sh.column_dimensions[col[0].column_letter].width = max(10, min(40, max(len(str(x.value or "")) for x in col) + 2))
    p = site / "quizebra-coastline.xlsx"; wb.save(p); files["xlsx"] = p
    lines = [meta["title"], "=" * len(meta["title"]), "", f"Version {VERSION}, data as of {DATA_DATE}. {URL}", "",
             "Method: " + meta["method"], "Coast: " + meta["coast_definition"], "",
             "License: " + meta["license"], "Attribution: " + meta["attribution"] + " (https://www.openstreetmap.org/copyright)",
             "How to cite: " + meta["cite"], "", "Sources:"] + ["- " + x for x in meta["sources"]] + ["", "Columns:"] + \
            [f"- {k}: {v}" for k, v in cols] + ["", "Files: quizebra-coastline-countries.csv, quizebra-coastline-areas.csv, "
             "quizebra-coastline-world.csv, quizebra-coastline.xlsx, quizebra-coastline.json (all under the same license)."]
    p = site / "README.txt"; p.write_text("\n".join(lines) + "\n", encoding="utf-8"); files["readme"] = p
    # the same files in the repository's data/ folder (archived on Zenodo with every release)
    import shutil
    (ROOT / "data").mkdir(exist_ok=True)
    for f in files.values():
        shutil.copyfile(f, ROOT / "data" / f.name)
    return c, u, w, files


def kb(p):
    n = p.stat().st_size
    return f"{max(1, round(n / 1024))} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.1f} MB"


# ---------------------------------------------------------------- figures
def fig_paradox(W, R):
    """world coastline by cell length, with the three reference totals"""
    pts = sorted([(core.ruler_km(r), float(W.set_index("res").loc[r, "world_km"])) for r in (4, 5, 6, 7)], reverse=True)
    GRID_LABEL = {round(core.ruler_km(r), 2): lab for r, _, lab in GRIDS}
    x0, x1, yb, yt = 70, 300, 214, 36
    lx = lambda v: x0 + (math.log(35.51 * 1.25) - math.log(v)) / (math.log(35.51 * 1.25) - math.log(1.92 / 1.25)) * (x1 - x0)
    ymax = 2_000_000
    ly = lambda v: yb - v / ymax * (yb - yt)
    s = ['<svg viewBox="0 0 420 250" role="img" aria-label="World coastline by grid cell length: ' +
         ", ".join(f"{fmt(v)} km on the {GRID_LABEL[round(r, 2)]} grid" for r, v in pts) + '; OpenStreetMap line 1.95 million km">',
         '<text class="ax" x="0" y="12">World coastline, km</text>']
    for v in (0, 500_000, 1_000_000, 1_500_000, 2_000_000):
        s.append(f'<line class="grid" x1="{x0}" x2="{x1}" y1="{ly(v):.1f}" y2="{ly(v):.1f}"/>'
                 f'<text class="ax" x="{x0 - 8}" y="{ly(v) + 4:.1f}" text-anchor="end">{"0" if v == 0 else f"{v / 1e6:.1f}M"}</text>')
    refs = [(R["polyline_world_km"], "OSM line", "full detail"), (WRI_WORLD, "WRI", "2000"), (FACTBOOK_WORLD, "CIA Factbook", "")]
    for v, lab, sub in refs:
        s.append(f'<line class="ref" x1="{x0}" x2="{x1}" y1="{ly(v):.1f}" y2="{ly(v):.1f}"/>'
                 f'<text class="ax" x="{x1 + 6}" y="{ly(v) + 4:.1f}">{lab}</text>')
    d = "M" + "L".join(f"{lx(r):.1f},{ly(v):.1f}" for r, v in pts)
    s.append(f'<path class="line" d="{d}"/>')
    for r, v in pts:
        s.append(f'<g><title>{GRID_LABEL[round(r, 2)]} grid: {fmt(v)} km</title><circle class="pt" cx="{lx(r):.1f}" cy="{ly(v):.1f}" r="5"/>'
                 f'<text class="val" x="{lx(r):.1f}" y="{ly(v) - 11:.1f}" text-anchor="middle">{v / 1e6:.2f}M</text></g>')
        s.append(f'<text class="ax" x="{lx(r):.1f}" y="238" text-anchor="middle">{GRID_LABEL[round(r, 2)]}</text>')
    s.append('</svg>')
    return "\n".join(s)


def fig_scatter(C, U, iso_name):
    """this dataset (5 km) against WRI, log-log, like for like as in validate.py"""
    wri = pd.read_csv(WRI_CSV)
    wri = wri[wri.iso3.notna() & wri.wri_km.notna()].set_index("iso3").wri_km
    ours = C.set_index("iso3").km_r6.copy()
    Ci = C.set_index("iso3")
    for iso in ("IRN", "RUS"):
        ours[iso] += Ci.loc[iso, "enclosed_shore_km"] * Ci.loc[iso, "km_r6"] / Ci.loc[iso, "polyline_km"]
    ours = ours.drop(["KAZ", "AZE", "TKM"])
    idx = ours.index.intersection(wri.index)
    df = pd.DataFrame({"o": ours[idx], "w": wri[idx]})
    df = df[(df.o > 0) & (df.w > 0)]
    x0, x1, yb, yt = 52, 410, 226, 30
    lo, hi = 1.0, 6.0   # log10 range 10 km .. 1,000,000 km
    lx = lambda v: x0 + (math.log10(v) - lo) / (hi - lo) * (x1 - x0)
    ly = lambda v: yb - (math.log10(v) - lo) / (hi - lo) * (yb - yt)
    s = [f'<svg viewBox="0 0 420 278" role="img" aria-label="Scatter plot of {len(df)} countries: coastline on the 5 km grid against the World Resources Institute value, on logarithmic axes; the points lie close to a straight line">',
         '<text class="ax" x="0" y="14">This dataset, 5 km grid (km)</text>']
    for e in range(1, 7):
        v = 10 ** e; lab = {1: "10", 2: "100", 3: "1k", 4: "10k", 5: "100k", 6: "1M"}[e]
        s.append(f'<line class="grid" x1="{x0}" x2="{x1}" y1="{ly(v):.1f}" y2="{ly(v):.1f}"/><text class="ax" x="{x0 - 6}" y="{ly(v) + 4:.1f}" text-anchor="end">{lab}</text>')
        s.append(f'<line class="grid" x1="{lx(v):.1f}" x2="{lx(v):.1f}" y1="{yt}" y2="{yb}"/><text class="ax" x="{lx(v):.1f}" y="{yb + 16}" text-anchor="middle">{lab}</text>')
    s.append(f'<text class="ax" x="{(x0 + x1) / 2:.0f}" y="{yb + 44}" text-anchor="middle">World Resources Institute (km)</text>')
    for iso, r in df.iterrows():
        s.append(f'<circle class="dot" cx="{lx(r.w):.1f}" cy="{ly(r.o):.1f}" r="3"><title>{esc(iso_name.get(iso, iso))}: {fmt(r.o)} km here, {fmt(r.w)} km WRI</title></circle>')
    s.append('</svg>')
    return "\n".join(s), len(df)


def fig_noaa(N):
    keys = [("km_r4", "35 km"), ("km_r5", "13 km"), ("km_r6", "5 km"), ("km_r7", "2 km")]
    x0, x1, yb, yt = 52, 262, 200, 36
    lx = lambda i: x0 + i * (x1 - x0) / 3
    y_lo, y_hi = 0.7, 1.0
    ly = lambda v: yb - (v - y_lo) / (y_hi - y_lo) * (yb - yt)
    gen = [N[k]["spearman_vs_general"] for k, _ in keys]; tid = [N[k]["spearman_vs_tidal"] for k, _ in keys]
    s = ['<svg viewBox="0 0 420 252" role="img" aria-label="Agreement with NOAA by grid cell length. With the general coastline: ' +
         ", ".join(f"{v:.2f}" for v in gen) + '. With the tidal shoreline: ' + ", ".join(f"{v:.2f}" for v in tid) + ', from 35 km to 2 km cells">',
         '<text class="ax" x="0" y="12">Rank correlation with NOAA</text>']
    for v in (0.7, 0.8, 0.9, 1.0):
        s.append(f'<line class="grid" x1="{x0}" x2="{x1}" y1="{ly(v):.1f}" y2="{ly(v):.1f}"/><text class="ax" x="{x0 - 8}" y="{ly(v) + 4:.1f}" text-anchor="end">{v:.1f}</text>')
    for vals, cls, lab in ((gen, "line", "General coastline"), (tid, "line2", "Tidal shoreline")):
        s.append(f'<path class="{cls}" d="M' + "L".join(f"{lx(i):.1f},{ly(v):.1f}" for i, v in enumerate(vals)) + '"/>')
        for i, v in enumerate(vals):
            s.append(f'<g><title>{lab}, {keys[i][1]} cells: {v:.2f}</title><circle class="{"pt" if cls == "line" else "pt2"}" cx="{lx(i):.1f}" cy="{ly(v):.1f}" r="5"/></g>')
        s.append(f'<text class="{"lab" if cls == "line" else "lab2"}" x="{x1 + 10}" y="{ly(vals[-1]) + 4:.1f}">{lab}</text>')
    for i, (_, lab) in enumerate(keys):
        s.append(f'<text class="ax" x="{lx(i):.1f}" y="{yb + 22}" text-anchor="middle">{lab}</text>')
    s.append(f'<text class="ax" x="{(x0 + x1) / 2:.0f}" y="{yb + 46}" text-anchor="middle">grid cell length</text>')
    s.append('</svg>')
    return "\n".join(s)


# ---------------------------------------------------------------- page
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir"); ap.add_argument("site_dir"); ap.add_argument("--published", default=DATA_DATE)
    ap.add_argument("--ne-dir", default=str(ROOT / "raw/natural_earth_10m/2026-12-11"), help="folder with the zipped Natural Earth layers")
    ap.add_argument("--wri", default=str(ROOT / "raw/wri_via_wikipedia/2026-12-11/wri_parsed.csv"), help="output of parse_wri.py")
    a = ap.parse_args()
    run, site = Path(a.run_dir), Path(a.site_dir)
    global NE_DIR, WRI_CSV
    NE_DIR, WRI_CSV = a.ne_dir, a.wri
    C, U, W, V, N, S, G, R, iso2 = load(run)
    c, u, w, files = write_downloads(C, U, W, R, iso2, site)
    name = dict(zip(C.iso3, C.name))
    Ci = C.set_index("iso3"); Wi = W.set_index("res")
    world5 = Wi.loc[6, "world_km"]
    top = c.head(10)
    nc = len(C); n_coastal = int((C.km_r6 > 0).sum()); n_ll = nc - n_coastal; n_areas = len(U)
    v6 = V["r6"]; fw = V["factbook_vs_wri"]
    vf, vw = v6["vs_factbook"], v6["vs_wri"]
    none_km = U[U.counted_in.isna()].km_r6.sum()
    fig2 = fig_paradox(W, R)
    fig3, n_sc = fig_scatter(C, U, name)
    fig4 = fig_noaa(N)
    fig1 = (run.parent / "fig_grid.svg").read_text(encoding="utf-8")
    wri_missing = ", ".join(name[i] for i in WRI_MISSING[:-1]) + " and " + name[WRI_MISSING[-1]]
    fin, est = Ci.loc["FIN"], Ci.loc["EST"]
    g = G
    gb = json.load(open(run.parent / "fig_grid_bergen.json"))   # make_fig_grid.py with bbox 4.4 59.95 6.6 60.95
    coastal = Ci[Ci.km_r6 > 0]
    se_med = coastal.km_r6_se.median()
    rel = (coastal.km_r6_se / coastal.km_r6)
    rel_max_iso = rel.idxmax()
    n_other = n_areas - nc
    Ui = U.set_index("unit")
    over_line = int(((U.km_r6 > U.polyline_km) & (U.polyline_km > 0)).sum())
    shrink = int((C[C.km_r6 > 0].km_r7 < C[C.km_r6 > 0].km_r4).sum())
    n_states = int(N["n_states"])
    cell_local = g["index_km"] / g["cells"]

    def row_top(r):
        return (f'<tr><td>{r.rank_5km}</td><td class="cl-left">{esc(r.country)}</td><td><strong>{fmt(r.coastline_km_5km)}</strong></td>'
                f'<td>{fmt(r.coastline_km_2km)}</td><td>{fmt(Ci.loc[r.iso3, "factbook_km"])}</td></tr>')

    all_rows = "\n".join(
        f'<tr><td>{r.rank_5km}</td><td class="cl-left">{esc(r.country)}</td><td><strong>{fmt(r.coastline_km_5km)}</strong></td>'
        f'<td>{fmt(Ci.loc[r.iso3, "factbook_km"])}</td></tr>' for r in c.itertuples())
    world_rows = "\n".join(
        f'<tr><td class="cl-left">{lab} grid</td><td>{res}</td><td>{core.ruler_km(res):.1f} km</td><td><strong>{fmt(Wi.loc[res, "world_km"])}</strong></td></tr>'
        for res, key, lab in sorted(GRIDS, key=lambda t: -core.ruler_km(t[0])))
    dl = [("countries_csv", "Countries", "CSV", "text/csv"), ("areas_csv", "All areas, incl. territories and Antarctica", "CSV", "text/csv"),
          ("world_csv", "World totals", "CSV", "text/csv"), ("readme", "License, sources and column descriptions", "Text", "text/plain"), ("xlsx", "Everything in one workbook", "Excel",
          "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"), ("json", "Everything with metadata", "JSON", "application/json")]
    dl_html = "\n".join(f'<li><a href="/geography/coastline/{files[k].name}" download>{lab}</a> <span class="cl-size">{fmt_} &middot; {kb(files[k])}</span></li>'
                        for k, lab, fmt_, _ in dl)
    dist = ",\n".join(f'      {{ "@type": "DataDownload", "encodingFormat": "{mime}", "contentUrl": "{URL}{files[k].name}" }}' for k, _, _, mime in dl)

    title = "Coastline Length of Every Country, Measured - Quizebra"
    desc = (f"Coastline length of all {nc} countries and their territories, measured with one method on OpenStreetMap "
            f"at four grid sizes. Free download as CSV, Excel and JSON.")
    abstract = (
        f"A coastline has no single true length: the finer you measure, the longer it gets. The most quoted figures, from the "
        f"CIA World Factbook, were measured at different scales for different countries, and the Factbook was discontinued in "
        f"February 2026. We measured every coastline on Earth the same way: a global grid of hexagons laid over the OpenStreetMap "
        f"coastline, counting the cells the coast passes through, at four cell sizes. On the 5&nbsp;km grid the world&rsquo;s "
        f"coastline is <strong>{fmt(world5)}&nbsp;km</strong>; {esc(top.country[0])} has the longest ({fmt(top.coastline_km_5km[0])}&nbsp;km), "
        f"followed by {esc(top.country[1])} ({fmt(top.coastline_km_5km[1])}&nbsp;km) and {esc(top.country[2])} ({fmt(top.coastline_km_5km[2])}&nbsp;km). "
        f"It ranks the countries in nearly the same order as the two established datasets, more closely than those two agree "
        f"with each other, and across US states it follows NOAA&rsquo;s coarse measurement on the coarse grid and its detailed one "
        f"on the fine grid. The coastline length by country, plus {n_other} territories and other areas, is free to download.")

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title}</title>
  <link rel="icon" type="image/png" href="/geography/shared/assets/brand/favicon.png" />
  <link rel="manifest" href="/manifest.json" />
  <meta name="theme-color" content="#000000" />
  <!-- GENERATED by quizebra_data/coastline/scripts/build_page.py from the run outputs. Do not edit; rebuild. -->
  <meta name="description" content="{esc(desc)}" />
  <link rel="canonical" href="{URL}" />
  <meta property="og:type" content="article" />
  <meta property="og:site_name" content="Quizebra" />
  <meta property="og:title" content="Coastline Length of Every Country" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:url" content="{URL}" />
  <meta property="og:image" content="https://quizebra.com/geography/shared/assets/brand/og-image.jpg" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="Quizebra - a zebra with colorful stripes" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="Coastline Length of Every Country" />
  <meta name="twitter:description" content="{esc(desc)}" />
  <meta name="twitter:image" content="https://quizebra.com/geography/shared/assets/brand/og-image.jpg" />
  <link rel="preload" href="/geography/shared/assets/fonts/Anton-Regular-v3.woff2" as="font" type="font/woff2" crossorigin />
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "Dataset",
    "name": "Coastline length of every country",
    "description": "Coastline length by country for {nc} countries, plus {n_other} territories, disputed areas and Antarctica, measured with one method: H3 hexagon grids of four cell sizes (about 35, 13, 5 and 2 km) laid over the OpenStreetMap coastline of {DATA_DATE}; every cell the coast passes through counts. World total on the 5 km grid: {fmt(world5)} km.",
    "url": "{URL}",
    "identifier": "https://doi.org/{DOI}",
    "version": "{VERSION}",
    "datePublished": "{a.published}",
    "temporalCoverage": "{DATA_DATE}",
    "spatialCoverage": {{ "@type": "Place", "name": "World" }},
    "keywords": ["coastline length", "coastline by country", "coastline paradox", "OpenStreetMap", "H3"],
    "variableMeasured": "Coastline length in kilometers at a stated grid cell size",
    "measurementTechnique": "Box counting on the H3 hexagon grid, mean of 20 random grid placements",
    "isAccessibleForFree": true,
    "license": "https://opendatacommons.org/licenses/odbl/1-0/",
    "creator": {{ "@type": "Organization", "name": "Quizebra", "url": "https://quizebra.com/" }},
{('    "sameAs": "https://doi.org/' + DOI + '",' + chr(10)) if DOI else ''}    "isBasedOn": ["https://osmdata.openstreetmap.de/data/land-polygons.html", "https://www.naturalearthdata.com/", "https://www.marineregions.org/"],
    "distribution": [
{dist}
    ]
  }}
  </script>
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    "itemListElement": [
      {{ "@type": "ListItem", "position": 1, "name": "Quizebra", "item": "https://quizebra.com/" }},
      {{ "@type": "ListItem", "position": 2, "name": "Geography", "item": "https://quizebra.com/geography/" }},
      {{ "@type": "ListItem", "position": 3, "name": "Coastline Length of Every Country", "item": "{URL}" }}
    ]
  }}
  </script>
  <link rel="stylesheet" href="/geography/shared/css/style.css" />
  <link rel="stylesheet" href="/geography/coastline/coastline.css" />
  <script src="/geography/shared/js/notranslate.js" defer></script><script src="/geography/shared/js/qz.js" defer></script>
</head>
<body class="cl-page has-topbar tb-whiz">
<div class="topbar" id="topbar-nav" data-topic="geography"><nav class="tb-nav" aria-label="Quizebra topics"><div class="tb-g tb-gl"><a class="tb-t on" style="--c:#6ee7b7" href="/geography/"><span class="tb-p">Geography</span></a><a class="tb-t" style="--c:#F77564" href="/brain/"><span class="tb-p">Brain</span></a></div><a class="tb-t tb-mm" style="--c:#e7e7e7" href="/"><span class="tb-p">Main menu</span></a><div class="tb-g tb-gr"><a class="tb-t" style="--c:#FF6172" href="/chess/"><span class="tb-p">Chess</span></a><a class="tb-t" style="--c:#7ec6ff" href="/football/"><span class="tb-p">Football</span></a></div></nav></div>
  <div class="wrap hub-wrap">
    <header class="site-header">
      <h1>Coastline Length of Every Country</h1>
      <p class="cl-kicker">One method for all</p>
      <p class="cl-byline">Quizebra Geography &middot; data as of <span style="white-space:nowrap">{DATA_DATE_TEXT}</span> &middot; version {VERSION}</p>
    </header>
    <main class="cl-paper">

    <section class="cl-abstract" aria-labelledby="cl-abstract">
      <h2 id="cl-abstract">Abstract</h2>
      <p>{abstract}</p>
    </section>

    <table class="cl-table" aria-describedby="cl-t1">
      <thead><tr><th>Rank</th><th class="cl-left">Country</th><th>5&nbsp;km grid</th><th>2&nbsp;km grid</th><th>CIA Factbook</th></tr></thead>
      <tbody>
{chr(10).join(row_top(r) for r in top.itertuples())}
      </tbody>
    </table>
    <p class="cl-cap" id="cl-t1"><b>Table 1.</b> The ten longest coastlines in km, ranked on the 5&nbsp;km grid. A finer grid follows more of the bays and islands of a large, detailed coast; the CIA Factbook mixed scales from country to country, and its Norway leaves out Svalbard.</p>

    <details class="cl-all">
      <summary>All {nc} countries</summary>
      <table class="cl-table">
        <thead><tr><th>Rank</th><th class="cl-left">Country</th><th>5&nbsp;km grid</th><th>CIA Factbook</th></tr></thead>
        <tbody>
{all_rows}
        </tbody>
      </table>
      <p class="cl-cap">Coastline in km. The {n_ll} landlocked countries share the last rank with 0&nbsp;km. The Factbook counts some countries differently (Norway without Svalbard, Morocco with Western Sahara). All four grid sizes are in the downloads (section 6).</p>
    </details>

    <h2><span class="cl-n">1</span> Why a New Dataset</h2>
    <p>The length of a coastline depends on the ruler. Measured in 100&nbsp;km steps, a coast cuts across its bays; measured in 1&nbsp;km steps, it follows them, and every island and inlet adds length. Lewis Fry Richardson showed this for real borders and coasts [1], and Benoit Mandelbrot made it famous as the coastline paradox [2]. A coastline figure is only meaningful together with the scale it was measured at, and only comparable with another figure measured at the same scale.</p>
    <p>The figures most often quoted come from the CIA World Factbook [3]. It gives one number per country without stating the scale, and neighboring values cannot all have been measured the same way: the Factbook gives Estonia {fmt(est.factbook_km)}&nbsp;km and Finland {fmt(fin.factbook_km)}&nbsp;km, although Finland&rsquo;s coast, with its many thousands of islands, is the more broken one: on the same grid it is {fin.km_r6 / est.km_r6:.1f} times as long as Estonia&rsquo;s. The CIA stopped publishing the Factbook on February 4, 2026, so its figures will not be revised.</p>
    <p>The main alternative, from the World Resources Institute (WRI) [4], measured every country on one map, the World Vector Shoreline at 1:250,000. It was computed in 2000, so it lists no value for {len(WRI_MISSING)} of today&rsquo;s coastal countries: {wri_missing} (Montenegro and Timor-Leste were not yet independent). It also counts the shore of the Caspian Sea as coast. We found no current table of coastline length by country that measures every country with one stated method and can be checked and updated.</p>

    <h2><span class="cl-n">2</span> Method</h2>
    <h3>2.1 What counts as coast</h3>
    <p>The coast is the edge of the land toward the sea, taken from the OpenStreetMap land polygons of {DATA_DATE_TEXT} [5], which follow the mean high water springs line. Sea means water connected to the world ocean at sea level. The Caspian Sea is not connected, so its shore is not counted (it is listed separately in the downloads), and Kazakhstan, Azerbaijan and Turkmenistan are landlocked, as on the UN list of landlocked developing countries. The coast follows bays, fjords and estuaries as far as OpenStreetMap maps them as sea; where a river ends and the sea begins is set by the mappers. Antarctica&rsquo;s coast is the edge of its ice shelves.</p>

    <h3>2.2 Countries and territories</h3>
    <p>The {nc} countries are the list Quizebra uses in its geography games: the 193 UN members plus the Vatican, Palestine, Kosovo and Taiwan. A country includes its integral parts: France its overseas regions such as French Guiana and R&eacute;union, Portugal the Azores and Madeira, Spain the Canary Islands, Ceuta and Melilla, Finland the &Aring;land Islands, the Netherlands Bonaire, Sint Eustatius and Saba, the United States Alaska and Hawaii, and Norway Svalbard and Jan Mayen. Territories with their own statute are separate areas: Greenland, the Faroe Islands, Puerto Rico, Hong Kong, French Polynesia and the British overseas territories, among others. Disputed areas follow the position of the United Nations, not who controls them (this decides where an area is counted; which countries are on the list is Quizebra&rsquo;s own choice): Crimea counts for Ukraine, Somaliland for Somalia and Northern Cyprus for Cyprus. Where the UN takes no position, the administering state counts. Western Sahara and the Paracel and Spratly Islands are separate areas that count for no country.</p>
    <p>Every one of the {n_areas} areas has its own row in the downloads, with the country it is counted in, so the data can be grouped differently. Together the areas cover the whole coast of the Earth; {fmt(none_km)}&nbsp;km of it (5&nbsp;km grid) is counted in none of the {nc} countries: territories such as Greenland, and Antarctica. Borders on land come from Natural Earth [6]; islands far from any border are assigned by the sea zones of Marine Regions [7].</p>

    <h3>2.3 Measuring</h3>
    <p>We use H3 [8], an open global grid of hexagons, at resolutions 4 to 7 (Table 2). The coastline is sampled every sixteenth of a cell edge, and every cell the coast passes through counts once. A cell shared by two countries is split by their share of the coast inside it. Each cell counts as 0.844 times the square root of its own area, about 5.1&nbsp;km on average on the 5&nbsp;km grid: a straight line passes through one hexagon per that many kilometers on average, so a straight coast gets its true length. H3 cells are not all the same size (on the 5&nbsp;km grid they count between about 4.0 and 5.6&nbsp;km), which is why each cell counts with its own size. On a smooth coast the cells add up to the length of the coast (Figure 1). Where a coast is more detailed than the cells, the grid smooths it like a ruler of the cell&rsquo;s size: around Bergen in Norway, with its fjords and skerries, the 5&nbsp;km grid counts {fmt(gb["index_km"])}&nbsp;km in an area of {gb["width_km"]} by {gb["height_km"]}&nbsp;km where the OpenStreetMap line, following every rock, is {fmt(gb["coast_polyline_km"])}&nbsp;km. Both are right at their scale; that is the coastline paradox of section 1. The grid is laid over the Earth in 20 random orientations; each value is the mean, and its standard error is the uncertainty: on the 5&nbsp;km grid at most &plusmn;{fmt(Ci.km_r6_se.max())}&nbsp;km (Canada), &plusmn;{se_med:.0f}&nbsp;km for the median coastal country, and at most {rel.max() * 100:.0f}% of the value ({esc(name[rel_max_iso])}).</p>

    <figure class="cl-fig cl-map" aria-describedby="cl-f1">
{fig1}
      <figcaption class="cl-cap" id="cl-f1"><b>Figure 1.</b> The Skeleton Coast of Namibia near Cape Cross ({g["width_km"]} by {g["height_km"]}&nbsp;km) on the 5&nbsp;km grid. The {g["cells"]} highlighted cells are the ones the coast passes through; they count as {fmt(g["index_km"])}&nbsp;km (cells here count about {cell_local:.1f}&nbsp;km each). The OpenStreetMap line of the same coast is {fmt(g["coast_polyline_km"])}&nbsp;km long: on a smooth coast the grid measures what the map shows. Map data &copy; <a href="https://www.openstreetmap.org/copyright" rel="noopener" target="_blank">OpenStreetMap contributors</a>.</figcaption>
    </figure>

    <h3>2.4 Tests on shapes of known length</h3>
    <p>Before measuring the world we measured shapes whose length is known, with the same code. Straight lines of 3,000&nbsp;km came out within {max(abs(S[f"r{r}"]["lines_ratio"] - 1) for r in (4, 5, 6, 7)) * 100:.1f}% of their length on every grid, and a circle of 500&nbsp;km radius within {max(abs(S[f"r{r}"]["circle_ratio"] - 1) for r in (4, 5, 6, 7)) * 100:.1f}%. For a Koch curve, a fractal whose length grows at a known rate as the ruler shrinks (dimension {S["koch"]["dimension_true"]:.3f}), the three coarser grids measured a dimension of {S["koch"]["dimension_measured"]:.3f}.</p>

    <h2><span class="cl-n">3</span> Results</h2>
    <p>The world&rsquo;s coastline is {fmt(Wi.loc[4, "world_km"])}&nbsp;km on the coarsest grid and {fmt(Wi.loc[7, "world_km"])}&nbsp;km on the finest, twice as long (Table 2, Figure 2). The OpenStreetMap line itself, at full map detail, is {R["polyline_world_km"] / 1e6:.2f} million km. The two established world totals lie far apart: 356,000&nbsp;km in the CIA Factbook and 1,634,701&nbsp;km at WRI.</p>
    <table class="cl-table" aria-describedby="cl-t2">
      <thead><tr><th class="cl-left">Grid</th><th>H3 resolution</th><th>Cell length</th><th>World coastline, km</th></tr></thead>
      <tbody>
{world_rows}
      </tbody>
    </table>
    <p class="cl-cap" id="cl-t2"><b>Table 2.</b> The world&rsquo;s coastline on the four grids. Cell length = the average length one cell counts for.</p>

    <figure class="cl-fig" aria-describedby="cl-f2">
{fig2}
      <figcaption class="cl-cap" id="cl-f2"><b>Figure 2.</b> The coastline paradox in numbers: the smaller the cells, the longer the world&rsquo;s coastline. Dashed: the OpenStreetMap line at full detail and the totals of WRI and the CIA Factbook.</figcaption>
    </figure>
    <p>{esc(top.country[0])} has the longest coastline on every grid. Rankings shift where coasts differ in detail: Chile and Norway, with their fjords and islands, rank {int(c.set_index("iso3").loc["CHL", "rank_5km"])} and {int(c.set_index("iso3").loc["NOR", "rank_5km"])} on the 5&nbsp;km grid but only {int(C.km_r4.rank(ascending=False, method="min")[C.iso3 == "CHL"].iloc[0])} and {int(C.km_r4.rank(ascending=False, method="min")[C.iso3 == "NOR"].iloc[0])} on the 35&nbsp;km grid. Small island states behave differently: an islet counts a whole cell on any grid, so for {shrink} countries, most of them island states such as Micronesia, Tuvalu and Kiribati, the coarsest grid gives more than the finest (section 5). {n_coastal} countries have a coast and {n_ll} are landlocked, the same {n_ll} as in the Factbook.</p>

    <h2><span class="cl-n">4</span> Comparison With Other Sources</h2>
    <p>There is no true length to check against, so we compared the ranking of countries with the two established datasets (Table 3), counting each country as that source does (for the Factbook, Norway without Svalbard and Morocco with Western Sahara; for WRI, the Caspian shore). Our 5&nbsp;km values put the countries in nearly the same order as WRI and in a similar order to the Factbook; both agree with ours more closely than the Factbook and WRI agree with each other. Large countries have long coasts in every source, so we also compared coastline relative to land area, which removes size: the order still agrees ({vw["size_free_spearman"]:.2f} with WRI, {vf["size_free_spearman"]:.2f} with the Factbook, {fw["size_free_spearman"]:.2f} between the two).</p>
    <table class="cl-table" aria-describedby="cl-t3">
      <thead><tr><th class="cl-left">Compared</th><th>Countries</th><th>Rank correlation</th><th>Same top 20</th></tr></thead>
      <tbody>
        <tr><td class="cl-left">This dataset and WRI</td><td>{vw["n"]}</td><td><strong>{vw["spearman"]:.2f}</strong></td><td>{vw["top20_overlap"]}</td></tr>
        <tr><td class="cl-left">This dataset and CIA</td><td>{vf["n"]}</td><td><strong>{vf["spearman"]:.2f}</strong></td><td>{vf["top20_overlap"]}</td></tr>
        <tr><td class="cl-left">CIA and WRI</td><td>{fw["n"]}</td><td><strong>{fw["spearman"]:.2f}</strong></td><td>{fw["top20_overlap"]}</td></tr>
      </tbody>
    </table>
    <p class="cl-cap" id="cl-t3"><b>Table 3.</b> Agreement between sources on the coastal countries both sources of a row list. Rank correlation (Spearman): 1 = the same order.</p>

    <figure class="cl-fig" aria-describedby="cl-f3">
{fig3}
      <figcaption class="cl-cap" id="cl-f3"><b>Figure 3.</b> This dataset (5&nbsp;km grid) against WRI for {n_sc} countries, both axes logarithmic. WRI is longer for nearly all countries ({1 / vw["median_ratio"]:.1f} times ours at the median) because its map is more detailed than a 5&nbsp;km grid; the order of the countries is nearly the same.</figcaption>
    </figure>

    <p>A third check uses the US National Oceanic and Atmospheric Administration (NOAA), which publishes two lengths for each US state [9]: the general coastline, which follows the general outline of the coast and enters sounds and bays only up to a point, and the tidal shoreline, which follows every bay and river up to where it is 100 feet wide. For {n_states} states on the ocean (New York and Connecticut are left out: NOAA&rsquo;s New York figure includes Great Lakes shore, and the general coastline listed for Connecticut is not from NOAA), our coarsest grid agrees best with the general coastline ({N["km_r4"]["spearman_vs_general"]:.2f}) and our finest grid best with the tidal shoreline ({N["km_r7"]["spearman_vs_tidal"]:.2f}), shifting step by step in between (Figure 4). That is consistent with grids that measure like rulers of their cell size, though {n_states} states are too few to be sure of the tidal trend.</p>
    <figure class="cl-fig" aria-describedby="cl-f4">
{fig4}
      <figcaption class="cl-cap" id="cl-f4"><b>Figure 4.</b> Agreement with NOAA&rsquo;s two measures across {n_states} US states, by grid cell length (rank correlation).</figcaption>
    </figure>

    <h2><span class="cl-n">5</span> Limits</h2>
    <ul>
      <li>The values are lengths at a stated grid size, not a true length; none exists. Compare values only within one grid size.</li>
      <li>On the finer grids the result depends on how completely OpenStreetMap maps rocks, tidal flats and river mouths, which differs between countries.</li>
      <li>Every islet counts at least one whole cell, so coasts made of many small islands come out long, on the 5&nbsp;km grid too. Unlike a ruler, a grid can then give more than the mapped line itself: on the 5&nbsp;km grid that happens for {over_line} areas, mostly island groups and very short coasts, among them the Maldives ({fmt(Ci.loc["MDV", "km_r6"])}&nbsp;km against an OpenStreetMap line of {fmt(Ci.loc["MDV", "polyline_km"])}&nbsp;km). The Spratly Islands measure {fmt(Ui.loc["SPRATLY", "km_r4"])}&nbsp;km on the 35&nbsp;km grid with a line of {fmt(Ui.loc["SPRATLY", "polyline_km"])}&nbsp;km. Atoll states are therefore long compared with continental coasts.</li>
      <li>Where a river or a marsh ends and the sea begins follows OpenStreetMap. In US states with wide marshes, such as Georgia and South Carolina, NOAA&rsquo;s tidal shoreline follows many creeks that OpenStreetMap counts as land or river.</li>
      <li>Assigning countries and disputed areas is a choice. We follow the UN; the area rows in the downloads allow any other grouping.</li>
      <li>The uncertainty covers only the placement of the grid, not errors in the map.</li>
    </ul>

    <h2><span class="cl-n">6</span> Data</h2>
    <ul class="cl-downloads">
{dl_html}
    </ul>
    <p>All four grid sizes, the uncertainty, the length of the OpenStreetMap line, the Caspian shore, ISO codes and a description of every column are included.</p>
    <p>License: <a href="https://opendatacommons.org/licenses/odbl/1-0/" rel="noopener license" target="_blank">Open Database License (ODbL)</a>, because the data are derived from OpenStreetMap. You may use, share and adapt them, also commercially, if you credit &ldquo;Quizebra (quizebra.com), contains data &copy; <a href="https://www.openstreetmap.org/copyright" rel="noopener" target="_blank">OpenStreetMap contributors</a>&rdquo; and share adapted data under the same license. The license, sources and column descriptions are also in README.txt.</p>
    <p>How to cite: Quizebra (2026). Coastline length of every country, version {VERSION}. {f'<a href="https://doi.org/{DOI}" rel="noopener" target="_blank">doi.org/{DOI}</a>' if DOI else 'quizebra.com/geography/coastline/'}</p>
    <p>The code that computes everything on this page, from the map to the tables and figures, is public: <a href="{REPO}" rel="noopener" target="_blank">github.com/lenus-solutions/quizebra-coastline</a>.</p>
    <p>Version {VERSION}, data as of {DATA_DATE_TEXT}. We plan to measure again once a year with a new OpenStreetMap snapshot. Corrections are welcome via the <a href="/contact/">contact page</a>.</p>

    <h2>References</h2>
    <ol class="cl-refs">
      <li>Lewis Fry Richardson. The problem of contiguity: an appendix to Statistics of Deadly Quarrels. General Systems Yearbook 6, 1961.</li>
      <li>Benoit Mandelbrot. How long is the coast of Britain? Science 156, 1967.</li>
      <li>Central Intelligence Agency. The World Factbook, 2025 edition (discontinued 2026). Values from the archive <a href="https://github.com/MilkMp/CIA-World-Factbooks-Archive-1990-2025" rel="noopener" target="_blank">github.com/MilkMp/CIA-World-Factbooks-Archive-1990-2025</a>, retrieved November 22, 2026.</li>
      <li>World Resources Institute. EarthTrends: Coastal and Marine Ecosystems, coastline length, 2000. Values and method description as listed in Wikipedia&rsquo;s List of countries and dependencies by length of coastline, retrieved December 11, 2026.</li>
      <li>OpenStreetMap contributors. Land polygons, processed by osmdata.openstreetmap.de, {DATA_DATE}. <a href="https://osmdata.openstreetmap.de/data/land-polygons.html" rel="noopener" target="_blank">osmdata.openstreetmap.de</a></li>
      <li>Natural Earth. Admin 0 map units and disputed areas, 1:10m. <a href="https://www.naturalearthdata.com/" rel="noopener" target="_blank">naturalearthdata.com</a></li>
      <li>Flanders Marine Institute (2024). Union of the ESRI Country shapefile and the Exclusive Economic Zones (version 4). <a href="https://doi.org/10.14284/698" rel="noopener" target="_blank">doi.org/10.14284/698</a></li>
      <li>H3, a hexagonal hierarchical geospatial indexing system. <a href="https://h3geo.org/" rel="noopener" target="_blank">h3geo.org</a></li>
      <li>NOAA Office for Coastal Management. Shoreline Mileage of the United States (tidal shoreline), <a href="https://coast.noaa.gov/data/docs/states/shorelines.pdf" rel="noopener" target="_blank">coast.noaa.gov</a>; general coastline from NOAA, The Coastline of the United States, 1975, as listed in Wikipedia&rsquo;s List of U.S. states and territories by coastline (via a Congressional Research Service report of 2006). Retrieved December 11, 2026.</li>
    </ol>

    <a class="hub-back" href="/geography/">Back to all geography games</a>
    </main>
    <footer class="site-footer">
      <a href="/#about">About</a><span class="footer-sep">&middot;</span><wbr><a href="/contact/">Contact</a><span class="footer-sep">&middot;</span><wbr><a href="/privacy/">Privacy</a><span class="footer-sep">&middot;</span><wbr><a href="/youtube/">YouTube</a><span class="footer-sep">&middot;</span><wbr><a href="https://www.tiktok.com/@quizebra_dot_com" target="_blank" rel="noopener">TikTok</a>
    </footer>
  </div>
</body>
</html>
"""
    assert "—" not in page, "em dash in page"
    # hand-written copies of the world total and the DOI elsewhere must match this build
    for f in (site.parent / "llms.txt", ROOT / "README.md", ROOT / ".zenodo.json"):
        if f.exists():
            assert fmt(world5) in f.read_text(encoding="utf-8"), f"{f}: world total {fmt(world5)} not found, update it"
    for f in (site.parent / "llms.txt", ROOT / "README.md", ROOT / "CITATION.cff"):
        if f.exists():
            assert DOI in f.read_text(encoding="utf-8"), f"{f}: DOI {DOI} not found, update it"
    (site / "index.html").write_text(page, encoding="utf-8")
    print(f"page {len(page) / 1024:.0f} KB;", ", ".join(f"{p.name} {kb(p)}" for p in files.values()))


if __name__ == "__main__":
    main()
