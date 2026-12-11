"""NOAA general coastline (1975, via CRS 2006) and tidal shoreline per US state, from the Wikipedia table."""
import csv, re, sys
src, out = sys.argv[1], sys.argv[2]
rows = []
text = re.sub(r"(\{\{flag(?:country)?\|[^}]*\}\})\s*\n\|", r"\1 ||", open(src, encoding="utf-8").read())
for line in text.splitlines():
    m = re.search(r"\{\{flag(?:country)?\|([^|}(]+)[^}]*\}\}\s*\|\|\s*(?:\{\{convert\|([\d,.]+)\|mi[^}]*\}\}|[^|]*)\s*\|\|\s*(?:\{\{nts\|\d+\}\}|[^|]*)\s*\|\|\s*(?:\{\{convert\|([\d,.]+)\|mi)?", line)
    if m:
        num = lambda s: float(s.replace(",", "")) if s else ""
        rows.append({"state": m.group(1).strip(), "general_coastline_mi": num(m.group(2)), "tidal_shoreline_mi": num(m.group(3))})
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows:
    print(r)
