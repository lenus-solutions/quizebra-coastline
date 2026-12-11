"""Copies the inputs the scripts need from the shared country_metrics folder into inputs/ for the public repository:
the country list (countries.csv) and the CIA World Factbook 2025 coastline and area values (public domain) used for comparison."""
import csv
from pathlib import Path
root = Path(__file__).resolve().parents[1]
src = root.parent / "country_metrics"
dst = root / "inputs"; dst.mkdir(exist_ok=True)
(dst / "countries.csv").write_bytes((src / "countries.csv").read_bytes())
rows = [r for r in csv.DictReader(open(src / "values.csv", encoding="utf-8")) if r["metric_id"] in ("coastline_km", "area_km2")]
with open(dst / "values.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), "rows")
