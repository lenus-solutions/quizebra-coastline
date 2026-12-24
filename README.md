# Coastline length of every country

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25101261.svg)](https://doi.org/10.5281/zenodo.25101261)

An open dataset of coastline length for 197 countries and 73 further areas (territories, disputed areas, Antarctica), measured with one method for the whole world. Results, method and figures: **https://quizebra.com/geography/coastline/**

## The data

The files in [`data/`](data/) are the release (version 1.0.2, data as of 2026-12-11):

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
- **Measuring:** a global [H3](https://h3geo.org/) hexagon grid at resolutions 4 to 7 (cell lengths about 35, 13, 5 and 2 km). The coast is sampled every 1/16 of a cell edge; every cell the coast passes through counts once, split between areas by their share of the coast in the cell, and counts as 0.844 times the square root of its own area (the mean length of a straight line through a hexagon). Mean of 20 placements of the grid (its standard position and 19 random rotations); the standard error is the uncertainty.
- **Countries and areas:** integral parts count with their country, territories with their own statute are separate areas, disputed areas follow the UN position. The decisions and the research behind them: [`reports/Coastline dataset country definitions.md`](reports/Coastline%20dataset%20country%20definitions.md).
- **Checks:** shapes of known length ([`scripts/test_synthetic.py`](scripts/test_synthetic.py)), rank agreement with the CIA World Factbook and WRI ([`scripts/validate.py`](scripts/validate.py)), and per US state with NOAA ([`scripts/us_states.py`](scripts/us_states.py)). Results in [`out/`](out/).

## Reproduce

Python 3.11 or newer with `geopandas shapely pyproj pyogrio scipy pandas numpy openpyxl` and `h3` version 4 or newer (this release: Python 3.14, h3 4.5.1). Commands below use `python`; on Windows `py` works the same.

1. Download the inputs (not included, see licenses):
   - OpenStreetMap land polygons, complete, WGS84 (`land-polygons-complete-4326.zip`): https://osmdata.openstreetmap.de/data/land-polygons.html (about 930 MB; this release used the file of 2026-12-11 02:02 UTC). Unzip it.
   - Natural Earth 1:10m, **keep them zipped** in one folder `<ne_dir>`: `ne_10m_admin_0_map_units.zip`, `ne_10m_admin_0_disputed_areas.zip`, `ne_10m_minor_islands.zip`, `ne_10m_land.zip`, `ne_10m_admin_1_states_provinces.zip` from https://www.naturalearthdata.com/
   - Marine Regions, union of country boundaries and EEZs, version 4: https://www.marineregions.org/downloads.php (download form; not redistributed here). Unzip it.
   - For the comparisons, the wikitext of the Wikipedia lists "List of countries and dependencies by length of coastline" and "List of U.S. states and territories by coastline" (`https://en.wikipedia.org/w/index.php?title=<title>&action=raw`), plus NOAA's https://coast.noaa.gov/data/docs/states/shorelines.pdf for reference.
2. Tests on shapes of known length: `python scripts/test_synthetic.py --rot 20 --json out/synthetic.json`
3. The measurement (about 90 minutes on a laptop; writes coast samples of several GB into `out/<run>/samples/`):
   `python scripts/compute_osm.py <land_polygons.shp> <ne_dir> <EEZ_land_union_v4_202410.shp> out/osm_<date> --res 4 5 6 7 --rot 20`
4. Comparisons:
   `python scripts/parse_wri.py <countries wikitext> <wri_parsed.csv>`
   `python scripts/validate.py out/osm_<date> <wri_parsed.csv>`
   `python scripts/parse_noaa_states.py <US states wikitext> <noaa_states.csv>`
   `python scripts/us_states.py out/osm_<date> <ne_dir> <noaa_states.csv> --rot 20`
   `python scripts/bootstrap_ci.py out/osm_<date> <wri_parsed.csv>` (95% intervals for the rank correlations, writes validation_ci.json)
5. Figure 1 and the Bergen example in the text:
   `python scripts/make_fig_grid.py <land_polygons.shp> out/fig_grid.svg out/fig_grid.json` (default area: Namibia near Cape Cross)
   `python scripts/make_fig_grid.py <land_polygons.shp> out/fig_grid_bergen.svg out/fig_grid_bergen.json 4.4 59.95 6.6 60.95 --place "The Norwegian coast around Bergen"`
6. Page and data files: `python scripts/build_page.py out/osm_<date> <site_dir> --ne-dir <ne_dir> --wri <wri_parsed.csv>` writes the page into `<site_dir>` and the files into `data/`. It stops if the world total or the DOI in README.md, .zenodo.json, CITATION.cff or the site's llms.txt no longer match.
7. Preprint PDF: `python scripts/build_preprint.py <site_dir> preprint/<name>.pdf` (needs playwright with Chromium).

`scripts/compute.py` is the same method on Natural Earth only (the prototype in `out/ne_prototype/`). `inputs/` holds the country list and the CIA World Factbook 2025 values used for comparison (public domain); `scripts/export_inputs.py` refreshes them.

## Versions

- 1.0.2 (2026-12-23): same measurements; corrected method wording (standard grid position plus 19 random rotations), citation format, bootstrap intervals for the comparisons.
- 1.0.1 (2026-12-11): same measurements; area names with their usual spelling, a sovereign_iso3 column, CSV files with a byte order mark for Excel, README.txt notes on rounding and encoding.
- 1.0 (2026-12-11): first release.

## License

- **Data** (`data/`, `out/`): [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/), because it is derived from OpenStreetMap. Credit "Quizebra (quizebra.com), contains data © OpenStreetMap contributors" and share adapted data under the same license. See [LICENSE-DATA.md](LICENSE-DATA.md).
- **Code** (`scripts/`): MIT, see [LICENSE](LICENSE).

Sources: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright); Natural Earth (public domain); Flanders Marine Institute (2024), Union of the ESRI Country shapefile and the Exclusive Economic Zones (version 4), https://doi.org/10.14284/698 (CC BY 4.0).

## Cite

Theiler, S. (2026). Coastline length of every country (version 1.0.2) [Data set]. Quizebra. https://doi.org/10.5281/zenodo.25101261

Method paper: Theiler, S. (2026). Coastline length of every country at four stated scales: an open dataset from OpenStreetMap and the H3 grid. EarthArXiv (preprint). https://doi.org/10.31223/X5V832

Corrections and questions: https://quizebra.com/contact/
