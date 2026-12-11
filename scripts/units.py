"""Build the world layer of units from Natural Earth 10m map units.

Rule (decided 2026-12-11, see reports/Coastline dataset country definitions.md):
- Every area with its own ISO 3166-1 code is its own unit; disputed or unclaimed
  areas are their own units too. Units cover the whole land surface of the earth,
  Antarctica included, so their coastlines add up to a world total.
- counted_in maps a unit to one of the 197 quizebra countries, or "" (counted in none):
  integral parts count with their state (French overseas regions, Aland, Caribbean
  Netherlands, Svalbard and Jan Mayen), territories with their own statute do not
  (Greenland, Puerto Rico, Hong Kong ...). Disputes follow the UN position
  (Crimea -> Ukraine, Somaliland -> Somalia, N. Cyprus -> Cyprus); where the UN has
  no position, the administering state. Western Sahara, Paracel Is., Spratly Is. and
  other unclaimed or contested features are counted in none.
"""
import geopandas as gpd
import pandas as pd
from shapely.ops import unary_union

# Natural Earth GU_A3 -> unit id (ISO 3166-1 alpha-3 where one exists).
# Anything not listed uses its ADM0_A3 code.
GU_TO_UNIT = {
    # France: integral overseas regions keep their own ISO code as unit
    "FXX": "FRA", "GUF": "GUF", "MTQ": "MTQ", "GLP": "GLP", "REU": "REU", "MYT": "MYT",
    # Norway
    "NOW": "NOR", "NSV": "SJM", "NJM": "SJM", "BVT": "BVT",
    # Netherlands
    "NLX": "NLD", "NLY": "BES",
    # Portugal (Azores and Madeira have no own ISO code)
    "PRX": "PRT", "PMD": "PRT", "PAZ": "PRT",
    # Finland
    "ALD": "ALA",
    # China
    "PFA": "PARACEL",
    # Australia: Indian Ocean Territories are two ISO units
    "CCK": "CCK", "CXR": "CXR",
    # New Zealand
    "TKL": "TKL",
}
ADM0_TO_UNIT = {
    "KOS": "XKX", "SDS": "SSD", "PSX": "PSE", "SAH": "ESH", "UMI": "UMI",
    "ATC": "ASHMORE", "CSI": "CORALSEA", "CLP": "CLIPPERTON",
    "ESB": "DHEKELIA", "WSB": "AKROTIRI", "CYN": "NCYPRUS", "CNM": "CYPBUFFER",
    "SOL": "SOMALILAND", "KAB": "BAIKONUR", "KAS": "SIACHEN", "USG": "GUANTANAMO",
    "SPI": "PATAGONIA_ICE", "PGA": "SPRATLY", "SCR": "SCARBOROUGH", "SER": "SERRANILLA",
    "BJN": "BAJONUEVO", "BRT": "BIRTAWIL", "BRI": "BRAZILIANI", "ALD": "ALA",
}
# unit -> counted_in, for units that are not themselves one of the 197
COUNTED_IN = {
    "GUF": "FRA", "MTQ": "FRA", "GLP": "FRA", "REU": "FRA", "MYT": "FRA",
    "SJM": "NOR", "BES": "NLD", "ALA": "FIN",
    "CRIMEA": "UKR", "SOMALILAND": "SOM", "NCYPRUS": "CYP", "CYPBUFFER": "CYP",
    "BAIKONUR": "KAZ", "GUANTANAMO": "CUB",
}


def load_units(ne_dir, countries197):
    mu = gpd.read_file(f"zip://{ne_dir}/ne_10m_admin_0_map_units.zip")
    da = gpd.read_file(f"zip://{ne_dir}/ne_10m_admin_0_disputed_areas.zip")
    mu = mu[["ADM0_A3", "GU_A3", "NAME", "SOVEREIGNT", "TYPE", "geometry"]].copy()

    def unit_of(r):
        if r.GU_A3 in GU_TO_UNIT:
            return GU_TO_UNIT[r.GU_A3]
        return ADM0_TO_UNIT.get(r.ADM0_A3, r.ADM0_A3)

    for k in GU_TO_UNIT:
        assert k in set(mu.GU_A3), f"GU_TO_UNIT key {k} not in Natural Earth"
    for k in ADM0_TO_UNIT:
        assert k in set(mu.ADM0_A3), f"ADM0_TO_UNIT key {k} not in Natural Earth"
    for b in ("B89", "B19"):
        assert b in set(da.BRK_A3), f"disputed area {b} missing"
    mu["unit"] = mu.apply(unit_of, axis=1)
    for k in COUNTED_IN:
        assert k in set(mu.unit) | {"CRIMEA"}, f"COUNTED_IN key {k} is no unit"

    # Crimea: cut from Russia, own unit counted in Ukraine (UNGA 68/262)
    crimea = da[da.BRK_A3 == "B89"].geometry.union_all()
    # Western Sahara: the part Natural Earth draws inside Morocco joins the ESH unit
    wsahara_mar = da[da.BRK_A3 == "B19"].geometry.union_all()
    rows = []
    for u, g in mu.groupby("unit"):
        geom = g.geometry.union_all()
        if u == "RUS":
            geom = geom.difference(crimea)
        if u == "MAR":
            geom = geom.difference(wsahara_mar)
        if u == "ESH":
            geom = unary_union([geom, wsahara_mar])
        first = g.iloc[0]
        name = first.NAME if len(g) == 1 else first.SOVEREIGNT
        rows.append({"unit": u, "name": name, "sovereignty_ne": first.SOVEREIGNT, "geometry": geom})
    rows.append({"unit": "CRIMEA", "name": "Crimea", "sovereignty_ne": "Russia (admin.), Ukraine (UN)", "geometry": crimea})
    units = gpd.GeoDataFrame(rows, crs=mu.crs)
    fix = {"PATAGONIA_ICE": "Southern Patagonian Ice Field", "ASHMORE": "Ashmore and Cartier Islands",
           "CORALSEA": "Coral Sea Islands", "CLIPPERTON": "Clipperton Island", "DHEKELIA": "Dhekelia",
           "AKROTIRI": "Akrotiri", "CYPBUFFER": "Cyprus UN Buffer Zone", "BAIKONUR": "Baikonur",
           "SIACHEN": "Siachen Glacier", "GUANTANAMO": "Guantanamo Bay", "SCARBOROUGH": "Scarborough Reef",
           "SERRANILLA": "Serranilla Bank", "BAJONUEVO": "Bajo Nuevo Bank", "BIRTAWIL": "Bir Tawil",
           "BRAZILIANI": "Brazilian Island", "CRIMEA": "Crimea", "GUF": "French Guiana", "MTQ": "Martinique",
           "GLP": "Guadeloupe", "REU": "Reunion", "MYT": "Mayotte", "BVT": "Bouvet Island", "ALA": "Aland Islands",
           "CCK": "Cocos (Keeling) Islands", "CXR": "Christmas Island", "TKL": "Tokelau",
           "ESH": "Western Sahara", "PARACEL": "Paracel Islands", "SPRATLY": "Spratly Islands",
           "SJM": "Svalbard and Jan Mayen", "BES": "Caribbean Netherlands", "ATA": "Antarctica",
           "UMI": "US Minor Outlying Islands", "SOMALILAND": "Somaliland", "NCYPRUS": "Northern Cyprus"}
    units["name"] = [countries197.get(u) or fix.get(u, n) for u, n in zip(units.unit, units.name)]

    def counted(u):
        if u in countries197:
            return u
        return COUNTED_IN.get(u, "")

    units["counted_in"] = units.unit.map(counted)
    missing = sorted(set(countries197) - set(units.counted_in))
    if missing:
        raise SystemExit(f"countries without any unit: {missing}")
    return units
