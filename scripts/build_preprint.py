"""Builds the EarthArXiv preprint PDF from the generated page, so page and paper never drift apart.

usage: py -I build_preprint.py <site_dir> <out.pdf> [<run_dir>]
  site_dir  the folder build_page.py wrote index.html to
  run_dir   default out/osm_2026-12-11 (for the numbers of the conclusion)
The text of sections 1 to 5, tables, figures and references come from index.html; the front matter, the
statements EarthArXiv and reviewers expect, and the appendix (all countries) are added here.
"""
import asyncio, json, sys, datetime
from pathlib import Path
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).parent))
import build_page as bp

site, out = Path(sys.argv[1]), Path(sys.argv[2])
run = Path(sys.argv[3]) if len(sys.argv) > 3 else bp.ROOT / "out/osm_2026-12-11"
CI = json.load(open(run / "validation_ci.json"))
soup = BeautifulSoup((site / "index.html").read_text(encoding="utf-8"), "html.parser")
main = soup.select_one("main.cl-paper")

TITLE = "Coastline length of every country at four stated scales: an open dataset from OpenStreetMap and the H3 grid"
A = bp.AUTHOR or {"name": "[Author name]", "orcid": "https://orcid.org/[ORCID iD]",
                  "affiliation": "Independent researcher, Switzerland", "email": "[email]"}
KEYWORDS = "coastline length; coastline paradox; fractal dimension; OpenStreetMap; H3; discrete global grid; open data"

abstract = main.select_one("section.cl-abstract p").decode_contents()
abstract = abstract.replace("<strong>", "").replace("</strong>", "").replace("is free to download.", "is openly available under the Open Database License.")
assert "openly available" in abstract
appendix = main.select_one("details.cl-all")
refs = main.select_one("ol.cl-refs")

# body: everything from section 1 up to (not including) section 6 "Data"
body, take = [], False
for el in main.find_all(recursive=False):
    if el.name == "h2" and el.select_one(".cl-n"):
        n = el.select_one(".cl-n").get_text()
        take = n in {"1", "2", "3", "4", "5"}
    if take:
        body.append(el)
# The page's Table 1 (top ten) sits above section 1; in the paper it follows the paragraph that cites it, and the
# tables are renumbered in order of first mention (world grids = Table 1, top ten = Table 2).
t1 = main.select_one('table[aria-describedby="cl-t1"]'); t1cap = main.select_one("#cl-t1")
html_body, placed = [], False
for el in body:
    html_body.append(str(el))
    if el.name == "p" and "on every grid (Table 1)" in el.get_text():
        html_body += [str(t1), str(t1cap)]; placed = True
assert placed, "top-ten table anchor paragraph not found"
html_body = "\n".join(html_body)
import re
for a, b in (("Why a New Dataset", "Why a new dataset"), ("Comparison With Other Sources", "Comparison with other sources")):
    html_body = html_body.replace(a, b)
# keep every table with its caption on one page
html_body = re.sub(r'(<table[^>]*class="cl-table"[^>]*>.*?</table>\s*<p class="cl-cap"[^>]*>.*?</p>)', r'<div class="tbl">\1</div>', html_body, flags=re.S)
html_body = html_body.replace("Table 1", "Table @").replace("Table 2", "Table 1").replace("Table @", "Table 2")
for a, b in (("the list Quizebra uses in its geography games", "the list used on quizebra.com, the website that hosts the dataset"),
             ("Quizebra&rsquo;s own choice", "the author&rsquo;s choice"), ("Quizebra\u2019s own choice", "the author\u2019s choice")):
    html_body = html_body.replace(a, b)
assert "Quizebra uses" not in html_body and "own choice" not in html_body.replace("author\u2019s choice", "").replace("author&rsquo;s choice", "")
# the paper describes the dataset, not the page's download list
for a, b in (("in the downloads", "in the dataset"), ("the area rows in the downloads", "the area rows in the dataset")):
    html_body = html_body.replace(a, b)
# figure and table numbers keep the page's numbering; Table 1 is now referenced from section 3
app_table = appendix.select_one("table"); app_cap = appendix.select_one("p.cl-cap")
landlocked = []
for tr in app_table.select("tbody tr"):
    td = [x.get_text() for x in tr.select("td")]
    if td[2] == "0":
        landlocked.append(td[1]); tr.decompose()
n_app = len(app_table.select("tbody tr"))
# two columns of short tables (each with its header), so the appendix fills its pages
_rows = [str(tr) for tr in app_table.select("tbody tr")]; _head = str(app_table.select_one("thead")); CH = 40
app_html = '<div class="cols">' + "".join(f'<table class="cl-table">{_head}<tbody>{"".join(_rows[k:k + CH])}</tbody></table>'
                                         for k in range(0, len(_rows), CH)) + "</div>"
landlocked_txt = ", ".join(sorted(landlocked))

V = bp.VERSION; DOI = bp.DOI; REPO = bp.REPO
VDOI = getattr(bp, "VERSION_DOI", None)   # the Zenodo DOI of this version, set after the release
cite_v = bp.cite_text().replace(f"https://doi.org/{DOI}", f"https://doi.org/{VDOI}" if VDOI else f"https://doi.org/{DOI}")
v_doi_txt = f" (<a href=\"https://doi.org/{VDOI}\">https://doi.org/{VDOI}</a>)" if VDOI else ""
statements = f"""
<h2><span class="cl-n">6</span> Data records</h2>
<p>The dataset has three tables, each as a CSV file, together in one Excel workbook and in one JSON file with metadata; a README describes every column. <i>Countries</i> has one row per country: rank, ISO 3166-1 codes, coastline on the four grids with the uncertainty of each, the length of the OpenStreetMap line, the Caspian shore, a landlocked flag and the areas summed into the country. <i>Areas</i> has one row per area (countries, their separately listed parts, territories, disputed areas and Antarctica) with its status, the country it is counted in, its sovereign state and a note. <i>World</i> has the world total and its uncertainty for each grid.</p>
<h2><span class="cl-n">7</span> Conclusions</h2>
<p>One method with a stated scale, applied to the current OpenStreetMap coastline, reproduces the established country rankings (rank correlation {CI["spearman"]["ours_vs_wri"]:.3f} with WRI and {CI["spearman"]["ours_vs_factbook"]:.3f} with the CIA Factbook) while covering all 197 countries and the territories, disputed areas and Antarctica. Because every value comes with its grid size, the coastline paradox becomes a documented choice rather than a hidden one: users can pick the scale that suits their question and compare values within it. Method, code and inputs are open, so the measurement can be repeated on future OpenStreetMap snapshots, which we plan to do once a year.</p>
<h2>Data availability</h2>
<p>The dataset is archived on Zenodo under the Open Database License 1.0 and cited as: {cite_v} This paper describes version {V}{v_doi_txt}; all versions are under the concept DOI <a href="https://doi.org/{DOI}">https://doi.org/{DOI}</a>. The data are also served with a description at <a href="{bp.URL}">{bp.URL}</a>. Contains data &copy; OpenStreetMap contributors.</p>
<h2>Code availability</h2>
<p>All code, from the map to the tables and figures of this paper, is public under the MIT license at <a href="{REPO}">{REPO}</a> and archived with each Zenodo release. The release was computed with Python 3.14 and h3 4.5.1, random seed 20261211; the confidence intervals of section 4 with seed 20261223.</p>
<h2>Competing interests</h2>
<p>The author operates quizebra.com, a website with geography quiz games that hosts the dataset and uses its values. There are no other competing interests.</p>
<h2>Funding</h2>
<p>This work received no external funding.</p>
<h2>Use of AI tools</h2>
<p>The author used an AI assistant (Claude, Anthropic) for programming and writing assistance. The author designed the study, made all methodological decisions, checked the results and takes responsibility for the content.</p>
<h2>Acknowledgments</h2>
<p>The coastline is the work of the OpenStreetMap contributors; the land polygons are processed by osmdata.openstreetmap.de.</p>
"""

CSS = """
@page { size: A4; margin: 22mm 20mm 20mm 20mm; }
:root { --accent: #1f8a66; --accent-rgb: 31, 138, 102; --text: #111; --text-soft: #555; --bg: #fff; }
body { font: 10.5pt/1.45 Cambria, "Times New Roman", serif; color: #111; margin: 0; }
h1 { font: 700 17pt/1.25 Cambria, "Times New Roman", serif; margin: 0 0 10pt; }
.authors { font-size: 11pt; margin: 0 0 2pt; } .aff { font-size: 9.5pt; color: #333; margin: 0 0 1pt; }
.note { font: 9pt/1.4 Arial, sans-serif; border: 1px solid #999; padding: 6pt 8pt; margin: 10pt 0 12pt; }
h2 { font: 700 12pt Arial, sans-serif; margin: 16pt 0 6pt; break-after: avoid; }
h3 { font: 700 10.5pt Arial, sans-serif; margin: 10pt 0 4pt; break-after: avoid; }
.cl-n { margin-right: 6pt; }
p { margin: 0 0 7pt; text-align: justify; hyphens: auto; }
p.cl-eq { text-align: center; font-size: 11.5pt; margin: 6pt 0 8pt; }
.abstract { margin: 8pt 0; } .abstract h2 { margin-top: 0; }
.kw { font-size: 9.5pt; }
a { color: #0b4f8a; text-decoration: none; }
.tbl { break-inside: avoid; }
table.cl-table { border-collapse: collapse; margin: 8pt auto 3pt; font: 8.8pt Arial, sans-serif; break-inside: avoid; }
table.cl-table th, table.cl-table td { padding: 2pt 7pt; text-align: right; border-bottom: 0.5pt solid #ccc; }
table.cl-table th { border-bottom: 1pt solid #333; } .cl-left { text-align: left !important; }
.cl-cap { font: 8.8pt/1.4 Arial, sans-serif; color: #222; text-align: left; margin: 3pt 0 10pt; }
figure { margin: 8pt auto 0; break-inside: avoid; width: 108mm; }
figure svg { display: block; width: 100%; height: auto; }
.cl-fig .ax { font: 400 13px Arial, sans-serif; fill: #444; }
.cl-fig .val { font: 700 12px Arial, sans-serif; fill: #111; }
.cl-fig .grid { stroke: rgba(0,0,0,0.12); stroke-width: 1; fill: none; }
.cl-fig .ref { stroke: rgba(0,0,0,0.5); stroke-width: 1; stroke-dasharray: 4 4; }
.cl-fig .line { stroke: var(--accent); stroke-width: 2; fill: none; }
.cl-fig .line2 { stroke: #111; stroke-width: 2; fill: none; stroke-dasharray: 6 4; }
.cl-fig .pt { fill: var(--accent); stroke: #fff; stroke-width: 2; } .cl-fig .pt2 { fill: #111; stroke: #fff; stroke-width: 2; }
.cl-fig .lab { font: 700 12px Arial, sans-serif; fill: var(--accent); } .cl-fig .lab2 { font: 700 12px Arial, sans-serif; fill: #111; }
.cl-fig .dot { fill: var(--accent); fill-opacity: 0.7; stroke: #fff; stroke-width: 0.6; }
.cl-map .sea { fill: #dbe8ef; } .cl-map .land { fill: #d8d2c4; } .cl-map .grid { stroke: rgba(0,0,0,0.15); stroke-width: 0.6; }
.cl-map .hit { fill: rgba(var(--accent-rgb), 0.3); stroke: var(--accent); stroke-width: 0.8; } .cl-map .coast { fill: none; stroke: #111; stroke-width: 0.7; }
ul { margin: 0 0 8pt; padding-left: 16pt; } li { margin: 0 0 3pt; text-align: justify; }
ol.cl-refs { font-size: 9pt; padding-left: 18pt; } ol.cl-refs li { text-align: left; }
.appendix .cols { column-count: 2; column-gap: 10mm; } .appendix .cols table { width: 100%; margin: 0 0 8pt; break-inside: avoid; } .appendix th { white-space: nowrap; } .appendix td:nth-child(2) { width: 52%; }
.appendix table.cl-table { font-size: 7.6pt; line-height: 1.15; break-inside: auto; } .appendix table.cl-table td, .appendix table.cl-table th { padding: 1pt 6pt; }
"""

doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{TITLE}</title><meta name="author" content="{A["name"]}"><style>{CSS}</style></head><body>
<h1>{TITLE}</h1>
<p class="authors">{A["name"]}</p>
<p class="aff">{A["affiliation"]} &middot; ORCID: <a href="{A["orcid"]}">{A["orcid"]}</a> &middot; Correspondence: {A.get("email", "[email]")}</p>
<div class="note">This is a non-peer-reviewed preprint submitted to EarthArXiv. Manuscript of {datetime.date.today().strftime("%B %-d, %Y") if sys.platform != "win32" else datetime.date.today().strftime("%B %#d, %Y")}; describes version {V} of the dataset, data as of {bp.DATA_DATE_TEXT}.</div>
<div class="abstract"><h2>Abstract</h2><p>{abstract}</p><p class="kw"><b>Keywords:</b> {KEYWORDS}</p></div>
{html_body}
{statements}
<h2>References</h2>
{str(refs)}
<div class="appendix"><h2>Appendix A. Coastline of every coastal country</h2>
<p class="cl-cap">Coastline in km on the 5&nbsp;km grid, ranked, with the CIA Factbook value for comparison. The Factbook counts some countries differently (Norway without Svalbard, Morocco with Western Sahara, the Netherlands without Bonaire, Sint Eustatius and Saba). All four grid sizes are in the dataset. The {len(landlocked)} landlocked countries (0 km, last rank) are: {landlocked_txt}.</p>
{app_html}
</div>
</body></html>"""
assert "—" not in doc, "em dash in preprint"
html_path = out.with_suffix(".html"); html_path.write_text(doc, encoding="utf-8")


async def pdf():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); p = await b.new_page()
        await p.goto(html_path.resolve().as_uri(), wait_until="load")
        hdr = '<div style="font:8px Arial;color:#666;width:100%;text-align:center;">Non-peer-reviewed preprint submitted to EarthArXiv</div>'
        ftr = '<div style="font:8px Arial;color:#666;width:100%;text-align:center;"><span class="pageNumber"></span> / <span class="totalPages"></span></div>'
        await p.pdf(path=str(out), format="A4", print_background=True, display_header_footer=True, header_template=hdr,
                    footer_template=ftr, margin={"top": "22mm", "bottom": "20mm", "left": "20mm", "right": "20mm"})
        await b.close()
asyncio.run(pdf())
try:   # PDF properties (author, keywords); Chromium sets only the title
    import pymupdf
    d = pymupdf.open(out); m = d.metadata
    m.update({"title": TITLE, "author": A["name"], "subject": "Non-peer-reviewed preprint submitted to EarthArXiv", "keywords": KEYWORDS})
    d.set_metadata(m); d.saveIncr(); d.close()
except ImportError:
    print("pymupdf not installed: PDF author and keywords not set")
print("wrote", out, "and", html_path.name)
