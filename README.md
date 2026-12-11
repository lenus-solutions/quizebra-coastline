# Coastline length of every country

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25101262.svg)](https://doi.org/10.5281/zenodo.25101262)

An open dataset of coastline length for 197 countries and 73 further areas (territories, disputed areas, Antarctica), measured with one method for the whole world. Results, method and figures: **https://quizebra.com/geography/coastline/**

## The data

The files in [`data/`](data/) are the release (version 1.0, data as of 2026-12-11):

| File | Content |
|---|---|
| `quizebra-coastline-countries.csv` | 197 countries, coastline on four grid sizes, uncertainty, ISO codes |
| `quizebra-coastline-areas.csv` | 270 areas that together cover the whole coast of the Earth, with the country each is counted in |
| `quizebra-coastline-world.csv` | World totals per grid size |
| `quizebra-coastline.xlsx` | All of the above in one workbook, with a README sheet |
| `quizebra-coastline.json` | All of the above with metadata |
| `README.txt` | License, sources and the meaning of every column |

Headline values are on the 5 km grid (H3 resolution 6). On that grid the world's coastline is 860,108 km.

## Method in short

- **Coast:** the edge of the OpenStreetMap land polygons (mean high water springs) toward sea that is connected to the world ocean. The Caspian Sea is not sea; its shore is listed separately. Antarctica at the ice shelf edge.
- **Measuring:** a global [H3](https://h3geo.org/) hexagon grid at resolutions 4 to 7 (cell lengths about 35, 13, 5 and 2 km). The coast is sampled every 1/16 of a cell edge; every cell the coast passes through counts once, split between areas by their share of the coast in the cell, and counts as 0.844 times the square root of its own area (the mean length of a straight line through a hexagon). Mean of 20 random placements (rotations) of the grid; the standard error is the uncertainty.
- **Countries and areas:** integral parts count with their country, territories with their own statute are separate areas, disputed areas follow the UN position. The decisions and the research behind them: [`reports/Coastline dataset country definitions.md`](reports/Coastline%20dataset%20country%20definitions.md).
- **Checks:** shapes of known length ([`scripts/test_synthetic.py`](scripts/test_synthetic.py)), rank agreement with the CIA World Factbook and WRI ([`scripts/validate.py`](scripts/validate.py)), and per US state with NOAA ([`scripts/us_states.py`](scripts/us_states.py)). Results in [`out/`](out/).

## Reproduce

Python 3.11 or newer with `geopandas shapely pyproj pyogrio scipy pandas numpy h3 openpyxl`.

1. Download the inputs into `raw/` (not included, see licenses):
   - OpenStreetMap land polygons, complete, WGS84: https://osmdata.openstreetmap.de/data/land-polygons.html (about 930 MB; this release used the file of 2026-12-11 02:02 UTC)
   - Natural Earth 1:10m: `ne_10m_admin_0_map_units`, `ne_10m_admin_0_disputed_areas`, `ne_10m_minor_islands`, `ne_10m_land`, `ne_10m_admin_1_states_provinces` from https://www.naturalearthdata.com/
   - Marine Regions, union of country boundaries and EEZs, version 4: https://www.marineregions.org/downloads.php (download form; not redistributed here)
   - For the comparisons: the Wikipedia lists "List of countries and dependencies by length of coastline" and "List of U.S. states and territories by coastline" (wikitext), parsed by `scripts/parse_wri.py` and `scripts/parse_noaa_states.py`
2. `py scripts/test_synthetic.py --rot 20 --json out/synthetic.json`
3. `py scripts/compute_osm.py <land_polygons.shp> <ne_dir> <marine_regions.shp> out/osm_<date> --res 4 5 6 7 --rot 20` (about 90 minutes on a laptop; writes coast samples of several GB)
4. `py scripts/validate.py out/osm_<date> <wri_parsed.csv>` and `py scripts/us_states.py out/osm_<date> <ne_dir> <noaa_states.csv>`
5. `py scripts/make_fig_grid.py ...` and `py scripts/build_page.py out/osm_<date> <site_dir>` build the page and the files in `data/`.

`scripts/compute.py` is the same method on Natural Earth only (the prototype in `out/ne_prototype/`). `inputs/` holds the country list and the CIA World Factbook 2025 values used for comparison (public domain).

## License

- **Data** (`data/`, `out/`): [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/), because it is derived from OpenStreetMap. Credit "Quizebra (quizebra.com), contains data © OpenStreetMap contributors" and share adapted data under the same license. See [LICENSE-DATA.md](LICENSE-DATA.md).
- **Code** (`scripts/`): MIT, see [LICENSE](LICENSE).

Sources: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright); Natural Earth (public domain); Flanders Marine Institute (2024), Union of the ESRI Country shapefile and the Exclusive Economic Zones (version 4), https://doi.org/10.14284/698 (CC BY 4.0).

## Cite

Quizebra (2026). Coastline length of every country, version 1.0. https://doi.org/10.5281/zenodo.25101262

Corrections and questions: https://quizebra.com/contact/
