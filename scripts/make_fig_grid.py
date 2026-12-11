"""Figure 1 of the method page: a real stretch of coast (OSM) with the 5 km H3 grid; the cells
the coast passes through are highlighted. Writes an SVG fragment (no <svg> wrapper attributes
beyond viewBox) plus a JSON with the numbers for the caption.
usage: py -I make_fig_grid.py <osm_shp> <out_svg> <out_json> [lon0 lat0 lon1 lat1] [--res 6]
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np
import pyogrio
import shapely
from shapely.geometry import box as sbox

sys.path.insert(0, str(Path(__file__).parent))
import core

ap = argparse.ArgumentParser()
ap.add_argument("osm_shp"); ap.add_argument("out_svg"); ap.add_argument("out_json")
ap.add_argument("bbox", nargs="*", type=float, default=[13.05, -22.05, 14.35, -20.85])
ap.add_argument("--res", type=int, default=6)
ap.add_argument("--place", default="The Skeleton Coast of Namibia near Cape Cross")
a = ap.parse_args()
x0, y0, x1, y1 = a.bbox
B = sbox(x0, y0, x1, y1)
df = pyogrio.read_dataframe(a.osm_shp, bbox=(x0, y0, x1, y1), columns=[])
land = shapely.union_all([g.intersection(B) for g in df.geometry.values])

# coast inside the box = land boundary minus the box frame
coast = land.boundary.difference(B.exterior.buffer(1e-6))
lines = [np.asarray(l.coords) for l in getattr(coast, "geoms", [coast]) if not l.is_empty and l.length > 0]
lo, la = [], []
for l in lines:
    x, y, _, _ = core.resample(l, core.edge_km(a.res) / 32)
    lo.append(x); la.append(y)
lo, la = np.concatenate(lo), np.concatenate(la)
cells = sorted({core.h3i.latlng_to_cell(y, x, a.res) for x, y in zip(lo, la)})
coast_km = sum(core.segment_lengths(l).sum() for l in lines)
cell_km = [core.K_HEX * math.sqrt(core.h3i.cell_area(c, unit="km^2")) for c in cells]

# all cells covering the box, for the faint grid
grid = core.h3i.h3shape_to_cells(core.h3i.LatLngPoly([(y, x) for x, y in B.buffer(0.05).exterior.coords]), a.res)

W = 420.0
lat0 = (y0 + y1) / 2; k = math.cos(math.radians(lat0))
sx = W / ((x1 - x0) * k); H = (y1 - y0) * sx
P = lambda x, y: ((x - x0) * k * sx, (y1 - y) * sx)


def path_of(poly_coords):
    pts = [P(x, y) for x, y in poly_coords]
    return "M" + "L".join(f"{px:.0f},{py:.0f}" for px, py in pts) + "Z"


def hexpath(c):
    return path_of([(lng, lat) for lat, lng in core.h3i.cell_to_boundary(c)])


land_s = shapely.union_all([p for p in getattr(land, "geoms", [land]) if p.area > 3e-5]).simplify(0.003)
land_paths = []
for p in getattr(land_s, "geoms", [land_s]):
    if p.geom_type != "Polygon" or p.is_empty:
        continue
    d = path_of(p.exterior.coords)
    for h in p.interiors:
        d += path_of(h.coords)
    land_paths.append(d)
coast_s = land_s.boundary.difference(B.exterior.buffer(1e-4))
coast_d = "".join("M" + "L".join(f"{P(x, y)[0]:.1f},{P(x, y)[1]:.1f}" for x, y in np.asarray(l.coords))
                  for l in getattr(coast_s, "geoms", [coast_s]) if l.length > 0)
svg = [f'<svg viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="{a.place} with a hexagon grid of about 5 km; {len(cells)} cells touched by the coast are highlighted">',
       f'<defs><clipPath id="cf-clip"><rect x="0" y="0" width="{W:.0f}" height="{H:.0f}"/></clipPath>'
       + '<path id="cf-land" fill-rule="evenodd" d="' + "".join(land_paths) + '"/></defs>',
       '<g clip-path="url(#cf-clip)">',
       f'<rect class="sea" x="0" y="0" width="{W:.0f}" height="{H:.0f}"/>',
       '<use class="land" href="#cf-land"/>',
       '<path class="grid" d="' + "".join(hexpath(c) for c in grid) + '"/>',
       '<path class="hit" d="' + "".join(hexpath(c) for c in cells) + '"/>',
       '<use class="coast" href="#cf-land"/>',
       '</g></svg>']
Path(a.out_svg).write_text("\n".join(svg), encoding="utf-8")
info = {"bbox": a.bbox, "res": a.res, "cells": len(cells), "index_km": round(sum(cell_km)),
        "coast_polyline_km": round(coast_km), "width_km": round((x1 - x0) * k * 111.32), "height_km": round((y1 - y0) * 111.32),
        "svg_bytes": len("\n".join(svg))}
json.dump(info, open(a.out_json, "w"), indent=1)
print(info)
