import sys, geopandas as gpd
D = sys.argv[1]
mu = gpd.read_file(f"zip://{D}/ne_10m_admin_0_map_units.zip")
print(len(mu), list(mu.columns)[:60])
cols = ["ADM0_A3","GU_A3","SOVEREIGNT","NAME","TYPE","ISO_A3"]
cols = [c for c in cols if c in mu.columns]
import pandas as pd
pd.set_option("display.width",250); pd.set_option("display.max_rows",400)
print(mu[cols].sort_values(cols[0]).to_string())
da = gpd.read_file(f"zip://{D}/ne_10m_admin_0_disputed_areas.zip")
c2 = [c for c in ["BRK_A3","BRK_NAME","SOVEREIGNT","ADM0_A3","NAME","TYPE","NOTE_BRK"] if c in da.columns]
print(da[c2].to_string())
