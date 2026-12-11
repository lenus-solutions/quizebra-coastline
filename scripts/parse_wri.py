"""Parse WRI (and the page's CIA) coastline values from the Wikipedia wikitext (validation only)."""
import csv, re, sys
from pathlib import Path
src = Path(sys.argv[1]); out = Path(sys.argv[2])
sys.path.insert(0, str(Path(__file__).parent)); import core  # noqa: E402
cm = core.inputs_dir() / "countries.csv"
names = {r["name"].lower(): r["iso3"] for r in csv.DictReader(open(cm, encoding="utf-8"))}
alias = {"united states": "USA", "russia": "RUS", "south korea": "KOR", "north korea": "PRK", "the bahamas": "BHS",
         "bahamas": "BHS", "the gambia": "GMB", "gambia": "GMB", "ivory coast": "CIV", "côte d'ivoire": "CIV",
         "east timor": "TLS", "timor-leste": "TLS", "cape verde": "CPV", "democratic republic of the congo": "COD",
         "republic of the congo": "COG", "congo": "COG", "federated states of micronesia": "FSM", "micronesia": "FSM",
         "vietnam": "VNM", "brunei": "BRN", "taiwan": "TWN", "palestine": "PSE", "state of palestine": "PSE",
         "eswatini": "SWZ", "czech republic": "CZE", "turkey": "TUR", "türkiye": "TUR", "myanmar": "MMR",
         "syria": "SYR", "iran": "IRN", "laos": "LAO", "moldova": "MDA", "tanzania": "TZA", "venezuela": "VEN",
         "bolivia": "BOL", "united kingdom": "GBR", "netherlands": "NLD", "kingdom of the netherlands": "NLD",
         "saint kitts and nevis": "KNA", "saint lucia": "LCA", "saint vincent and the grenadines": "VCT",
         "são tomé and príncipe": "STP", "sao tome and principe": "STP", "vatican city": "VAT", "kosovo": "XKX",
         "north macedonia": "MKD", "irl": "IRL", "united arab emirates": "ARE", "congo, republic of the": "COG", "congo, democratic republic of the": "COD", "swaziland": "SWZ", "denmark": "DNK", "france": "FRA", "china": "CHN"}
rows = []
for line in src.read_text(encoding="utf-8").splitlines():
    m = re.match(r"\|\s*(?:'')?(?:style=\"[^\"]*\"\s*\|\s*)?\{\{(?:flag|flagcountry|flagu)\|([^}|]+)[^}]*\}\}(?:'')?[^|]*\|\|\s*([^|]*?)\s*\|\|\s*(?:\{\{nts\|)?([^|}]*)", line)
    if not m:
        continue
    name, wri, cia = m.group(1).strip(), m.group(2), m.group(3)
    num = lambda s: float(s.replace(",", "").strip()) if re.fullmatch(r"[\d,.\s]+", s.strip() or "x") else None
    iso = names.get(name.lower()) or alias.get(name.lower(), "")
    rows.append({"name_wiki": name, "iso3": iso, "wri_km": num(wri), "cia_wiki_km": num(cia)})
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), "rows;", sum(1 for r in rows if r["iso3"] and r["wri_km"] is not None), "with iso3 and WRI")
print("unmatched:", [r["name_wiki"] for r in rows if not r["iso3"]])
