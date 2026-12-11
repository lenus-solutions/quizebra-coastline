"""Core of the Quizebra coastline index (shared by compute.py and test_synthetic.py).

Method: H3 box counting. A coast is sampled densely (spacing = edge/16 of the
resolution); every H3 cell hit by the coast counts once, split between units by
their share of the coast length inside the cell. km per cell = 0.844 * sqrt(area):
a straight line crosses on average 0.735 hexagons per edge length.
"""
import math
import numpy as np
import h3.api.basic_int as h3i
from pyproj import Geod

GEOD = Geod(ellps="WGS84")
K_HEX = 0.844
SAMPLES_PER_EDGE = 16
STRIDE = 4  # cells looked up every STRIDE samples; densely only where the cell changes


def inputs_dir():
    """Country list and Factbook comparison values. Locally they live in the shared country_metrics
    folder next to this project; in the public repository a copy is in inputs/ (scripts/export_inputs.py)."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    shared = root.parent / "country_metrics"
    return shared if (shared / "values.csv").exists() else root / "inputs"


def edge_km(res):
    return h3i.average_hexagon_edge_length(res, unit="km")


def ruler_km(res):
    return K_HEX * math.sqrt(h3i.average_hexagon_area(res, unit="km^2"))


def segment_lengths(ring):
    """Geodesic km per segment; artificial edges (antimeridian cut, south pole edge) get 0."""
    lon1, lat1, lon2, lat2 = ring[:-1, 0], ring[:-1, 1], ring[1:, 0], ring[1:, 1]
    _, _, L = GEOD.inv(lon1, lat1, lon2, lat2)
    L = L / 1000.0
    art = ((np.abs(lon1) > 179.9999) & (np.abs(lon2) > 179.9999) & (np.abs(lon1 - lon2) < 1e-9)) | \
          ((lat1 < -89.99) & (lat2 < -89.99))
    L[art] = 0.0
    return L


def resample(ring, spacing_km, L=None):
    """Evenly spaced samples along a ring by cumulative length.
    Returns lon, lat, weight_km (equal, sums to ring length), segment index."""
    if L is None:
        L = segment_lengths(ring)
    cum = np.concatenate([[0.0], np.cumsum(L)])
    total = cum[-1]
    if total <= 0:
        e = np.array([])
        return e, e, e, np.array([], dtype=int)
    n = max(1, int(math.ceil(total / spacing_km)))
    pos = (np.arange(n) + 0.5) * total / n
    seg = np.searchsorted(cum, pos, side="right") - 1
    f = (pos - cum[seg]) / L[seg]
    lon = ring[seg, 0] + (ring[seg + 1, 0] - ring[seg, 0]) * f
    lat = ring[seg, 1] + (ring[seg + 1, 1] - ring[seg, 1]) * f
    return lon, lat, np.full(n, total / n), seg


def _lookup(lat, lon, res):
    f = h3i.latlng_to_cell
    return np.fromiter((f(a, b, res) for a, b in zip(lat.tolist(), lon.tolist())), dtype=np.uint64, count=len(lat))


def cells_refined(lat, lon, ring_id, res, stride=STRIDE):
    """H3 cell of every sample. Looks up every `stride`-th sample; between two looked-up
    samples of the same ring in the same cell, the samples in between are in that cell too
    (hexagons are convex, the path between is near straight). Elsewhere every sample is looked up."""
    N = len(lat)
    if N == 0:
        return np.array([], dtype=np.uint64)
    starts = np.flatnonzero(np.diff(ring_id)) + 1
    idx = np.unique(np.concatenate([np.arange(0, N, stride), starts, starts - 1, [0, N - 1]]))
    cidx = _lookup(lat[idx], lon[idx], res)
    cells = np.zeros(N, dtype=np.uint64)
    cells[idx] = cidx
    k = np.searchsorted(idx, np.arange(N), side="right") - 1  # left looked-up neighbor
    k = np.minimum(k, len(idx) - 2) if len(idx) > 1 else k
    inner = np.ones(N, bool); inner[idx] = False
    if len(idx) > 1:
        same = (cidx[:-1] == cidx[1:]) & (ring_id[idx[:-1]] == ring_id[idx[1:]])
        fill = inner & same[k]
        cells[fill] = cidx[k[fill]]
        need = inner & ~same[k]
    else:
        need = inner
    if need.any():
        cells[need] = _lookup(lat[need], lon[need], res)
    return cells


def rotation(rng):
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    a, b, c, d = q
    return np.array([
        [a*a+b*b-c*c-d*d, 2*(b*c-a*d), 2*(b*d+a*c)],
        [2*(b*c+a*d), a*a-b*b+c*c-d*d, 2*(c*d-a*b)],
        [2*(b*d-a*c), 2*(c*d+a*b), a*a-b*b-c*c+d*d]])


def to_xyz(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la)*np.cos(lo), np.cos(la)*np.sin(lo), np.sin(la)], axis=-1)


def rotate(lon, lat, R):
    x, y, z = (to_xyz(lon, lat) @ R.T).T
    return np.degrees(np.arctan2(y, x)), np.degrees(np.arcsin(np.clip(z, -1, 1)))


def index_km(lon, lat, w, unit_idx, ring_id, res, R, n_units):
    """One grid placement: km and cell share per unit, and the world total."""
    rl, ra = rotate(lon, lat, R)
    cells = cells_refined(ra, rl, ring_id, res)
    # group (cell, unit) -> coast length
    order = np.lexsort((unit_idx, cells))
    c, u, ww = cells[order], unit_idx[order], w[order]
    brk = np.flatnonzero((np.diff(c) != 0) | (np.diff(u) != 0)) + 1
    st = np.concatenate([[0], brk])
    cu_c, cu_u, cu_w = c[st], u[st], np.add.reduceat(ww, st)
    cb = np.flatnonzero(np.diff(cu_c) != 0) + 1
    cst = np.concatenate([[0], cb])
    cell_tot = np.add.reduceat(cu_w, cst)
    ucells = cu_c[cst]
    area = np.fromiter((h3i.cell_area(int(x), unit="km^2") for x in ucells.tolist()), dtype=float, count=len(ucells))
    per_cell_km = K_HEX * np.sqrt(area)
    cid = np.repeat(np.arange(len(ucells)), np.diff(np.concatenate([cst, [len(cu_c)]])))
    share = cu_w / cell_tot[cid]
    km = np.bincount(cu_u, weights=share * per_cell_km[cid], minlength=n_units)
    cellshare = np.bincount(cu_u, weights=share, minlength=n_units)
    return km, cellshare, per_cell_km.sum()
