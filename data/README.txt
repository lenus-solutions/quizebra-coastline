Coastline length of every country
=================================

Version 1.0.2, data as of 2026-12-11. https://quizebra.com/geography/coastline/

Method: H3 box counting: a global hexagon grid (resolutions 4 to 7) laid over the OpenStreetMap coastline; every cell the coast passes through counts as 0.844 x sqrt(cell area); 4 grid sizes; mean of 20 grid placements (standard position and 19 random rotations).
Coast: Edge of the land (OpenStreetMap land polygons, mean high water springs) toward sea connected to the world ocean. The Caspian Sea is not sea. Antarctica at the ice shelf edge.

License: Open Database License (ODbL) 1.0, https://opendatacommons.org/licenses/odbl/1-0/
Attribution: Quizebra (quizebra.com), contains data (c) OpenStreetMap contributors (https://www.openstreetmap.org/copyright)
How to cite: Theiler, S. (2026). Coastline length of every country (version 1.0.2) [Data set]. Quizebra. https://doi.org/10.5281/zenodo.25101261

Sources:
- OpenStreetMap land polygons, osmdata.openstreetmap.de, snapshot 2026-12-11 (ODbL, (c) OpenStreetMap contributors)
- Natural Earth 1:10m admin-0 map units and disputed areas (public domain)
- Flanders Marine Institute (2024). Union of the ESRI Country shapefile and the Exclusive Economic Zones (version 4). https://doi.org/10.14284/698 (CC BY 4.0; used to assign islands, not redistributed)

Columns:
- rank_5km: Rank by coastline length on the 5 km grid (ties share a rank).
- iso3 / iso2: ISO 3166-1 codes (XKX for Kosovo).
- area_id: Areas file: ISO 3166-1 alpha-3 code, or a name for areas without one (CRIMEA, PARACEL, SPRATLY ...).
- status: Areas file: country, integral part, territory, disputed, leased, unclaimed or antarctica.
- counted_in: Areas file: the country (iso3) an area is counted in; empty = counted in none of the 197 countries.
- sovereign: Areas file: the state an area belongs to (for territories such as Greenland: Denmark); empty for disputed and unclaimed areas and Antarctica.
- sovereign_iso3: Areas file: ISO 3166-1 alpha-3 code of the sovereign state.
- note: Areas file: how an area is counted, and for countries with separately listed parts which parts are left out of that row.
- coastline_km_5km: Coastline in km measured on the H3 grid of resolution 6 (average cell length 5.07 km). The headline value.
- coastline_km_2km / 13km / 35km: The same on H3 resolution 7, 5 and 4 (average cell length 1.92, 13.42 and 35.51 km).
- uncertainty_km_*: Standard error of the mean over 20 placements of the grid (its standard position and 19 random rotations). Covers grid placement only, not map errors.
- osm_line_km: Length of the OpenStreetMap coastline line itself, at full map detail (no grid).
- caspian_shore_km: Shore of the Caspian Sea (OpenStreetMap line length). Not counted as coastline.
- landlocked: true if the country has no coast on the world ocean (written True/False in the CSV files).
- areas_included: Countries file: the areas (area_id) summed into the country.
- note on rounding: Values are rounded to whole km; sums of rounded rows can differ from the totals by a few km.
- note on encoding: The CSV files are UTF-8 with a byte order mark, so Excel shows accented names correctly.
- note on iso2: Namibia's code is NA; some tools read it as a missing value (in pandas use keep_default_na=False).

Files: quizebra-coastline-countries.csv, quizebra-coastline-areas.csv, quizebra-coastline-world.csv, quizebra-coastline.xlsx, quizebra-coastline.json (all under the same license).
