#!/usr/bin/env python3
"""Build the lab website.

Each page's body lives in src/<name>.html. This script wraps it in the shared
header, navigation and footer and writes <name>.html at the repo root, which
GitHub Pages serves as is. It also bolds "Liu SL" in the publication list,
adds the jump-to-year menu there, and writes sitemap.xml. Standard library only.

    python3 tools/build.py
"""
from pathlib import Path
import html
import json
import re
import hashlib
from datetime import date

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://shaolunliu.github.io/algae-lab/"
SITE_NAME = "藻類分子生態實驗室 Algal Molecular Ecology Lab"
OG_IMAGE = BASE_URL + "images/old-site/home/home-06-algal-reef.jpg"

# (file name, nav label, page title shown in the band (None = page has its own hero),
#  meta description, html lang)
PAGES = [
    ("index", "Home 首頁", None,
     "Algal Molecular Ecology Lab (藻類分子生態實驗室) at Tunghai University, Taiwan, led by Prof. Shao-Lun (Allen) Liu 劉少倫. "
     "Research on red algae, algal reefs, extremophilic Cyanidiales, seaweed diversity, eDNA and alien algae.", "en"),
    ("research", "Research 研究", "Research 研究主題",
     "Research themes of the Algal Molecular Ecology Lab, Tunghai University: polyextremophilic Cyanidiales, Taoyuan algal reef ecology, "
     "seaweed and freshwater red algal diversity, seaweed-coral competition, and alien algae.", "en"),
    ("publications", "Publications 著作", "Publications 著作",
     "Full publication list of Prof. Shao-Lun (Allen) Liu 劉少倫 and the Algal Molecular Ecology Lab, Tunghai University, 2004 to now.", "en"),
    ("outreach", "Outreach 科普", "科普與媒體 Outreach",
     "劉少倫談藻礁、藍碳、外來藻類與環境DNA的科普文章、專家意見與媒體受訪。Popular-science writing and media work by Shao-Lun (Allen) Liu.", "zh-Hant"),
    ("culture-collection", "Culture collection 藻種庫", "THAL culture collection 藻種庫",
     "Tung-Hai Algal Lab (THAL) culture collection of Cyanidiales and other microalgae from geothermal areas of the West Pacific Island Chain.", "en"),
    ("gallery", "Gallery 相簿", "Gallery 相簿",
     "Algae photo gallery of the Algal Molecular Ecology Lab, Tunghai University.", "en"),
    ("about", "Members 成員", "Members 成員",
     "About the Algal Molecular Ecology Lab, Tunghai University: research focus on red algae and current lab members.", "en"),
]

# Title band photo and one-line subtitle for each inner page.
BANDS = {
    "research": ("images/old-site/home/home-06-algal-reef.jpg", "From acidic hot springs to coral reefs"),
    "publications": ("images/old-site/publications/pub-field-02-algal-reef-quadrat.jpg", "Journal papers, books and book chapters, 2004 to now"),
    "outreach": ("images/old-site/publications/pub-field-03-intertidal-ulva-flat.jpg", "科普文章、專家意見與媒體受訪"),
    "culture-collection": ("images/old-site/about/about-01-endolithic-cyanidiales.jpg", "Tung-Hai Algal Lab strains from geothermal areas"),
    "gallery": ("images/old-site/publications/pub-field-09-coral-with-algal-turf.jpg", "Algae we meet in the field and under the microscope"),
    "about": ("images/old-site/publications/pub-field-01-beach-team.jpg", "Who we are and the people in the lab"),
}

JSON_LD = {
    "@context": "https://schema.org",
    "@type": "Person",
    "name": "Shao-Lun Liu",
    "alternateName": ["劉少倫", "Allen Liu", "Shao-Lun (Allen) Liu"],
    "jobTitle": "Professor",
    "url": BASE_URL,
    "image": BASE_URL + "images/old-site/home/home-03-allen-portrait.jpg",
    "affiliation": {
        "@type": "CollegeOrUniversity",
        "name": "Tunghai University, Department of Life Science & Center for Ecology and Environment",
    },
    "alumniOf": ["University of British Columbia", "National Changhua University of Education"],
    "knowsAbout": ["Phycology", "Red algae", "Algal reefs", "Cyanidiales", "Environmental DNA", "Molecular ecology", "Seaweed taxonomy"],
    "sameAs": [
        "https://orcid.org/0000-0002-4936-0459",
        "https://scholar.google.com/citations?user=tdEoWGMAAAAJ&hl=en",
    ],
}

TEMPLATE = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{site}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="assets/favicon.png">
<link rel="stylesheet" href="assets/style.css?v={css_v}">
{jsonld}</head>
<body>
<a class="skip-link" href="#main">Skip to main content</a>
<header class="site-header">
  <div class="inner">
    <a class="brand" href="index.html"><img src="assets/logo-192.png" alt="Anatomy of Algal Reef logo"><span>藻類分子生態實驗室<small>Algal Molecular Ecology Lab</small></span></a>
    <details class="nav-toggle" open>
      <summary>Menu 選單</summary>
      <nav class="site-nav" aria-label="Main">
        <ul>
{nav}
        </ul>
      </nav>
    </details>
  </div>
</header>
<script>if (window.matchMedia("(max-width: 760px)").matches) document.querySelector(".nav-toggle").removeAttribute("open");</script>
{band}<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="inner">
    <div>
      <p class="footer-title">藻類分子生態實驗室<br>Algal Molecular Ecology Lab</p>
      <p>Department of Life Science &amp; Center for Ecology and Environment, Tunghai University, Taiwan</p>
    </div>
    <div>
      <p class="footer-title">Contact</p>
      <p>shaolunliu(at)thu.edu.tw<br>shaolunliu(at)gmail.com</p>
    </div>
    <div>
      <p class="footer-title">Links</p>
      <p><a href="https://orcid.org/0000-0002-4936-0459">ORCID</a><br><a href="https://scholar.google.com/citations?user=tdEoWGMAAAAJ&amp;hl=en">Google Scholar</a><br><a href="outreach.html">科普與媒體</a></p>
    </div>
  </div>
</footer>
</body>
</html>
"""


HOME_LATEST = 5  # how many papers the Home page shows under "Latest papers"


def latest_papers() -> str:
    """Home-page "Latest papers" list, read from src/publications.html.

    src/home-latest.json says which papers to feature (by a piece of their title, in the
    order shown), the tag beside each, and optional shorter title/journal for the Home page.
    Title, link, journal and year come from the publication list, which is only read, never
    changed. The first HOME_LATEST entries are shown; new ORCID papers are added on top.
    """
    pubs = (ROOT / "src" / "publications.html").read_text(encoding="utf-8")
    journal_part = pubs.split("Books &amp; book chapters")[0]
    picks = json.loads((ROOT / "src" / "home-latest.json").read_text(encoding="utf-8"))["papers"]
    items = re.findall(r"<li>(.*?)</li>", journal_part, flags=re.S)
    rows = []
    for pick in picks:
        item = next((i for i in items if pick["match"] in re.sub(r"<[^>]+>", "", i)), None)
        if item is None:
            print(f"warning: home-latest.json: no paper matches {pick['match']!r}")
            continue
        link = re.search(r'<a href="([^"]+)">(.*?)</a>', item, flags=re.S)
        # The journal is the first italic text after the title (titles can hold italic names).
        jm = re.compile(r"<i>(.*?)</i>").search(item, link.end() if link else 0)
        journal = pick.get("journal") or (jm.group(1) if jm else "")
        if pick.get("title"):
            title = pick["title"]
        elif link:
            title = link.group(2)
        else:  # no link: the text between "YEAR. " and the journal
            tm = re.search(r"\b(?:19|20)\d\d[a-z]?\.\s*(.*?)\s*<i>", item, flags=re.S)
            title = tm.group(1) if tm else ""
        title = title.strip().rstrip(".").strip()
        if link:
            title = f'<a href="{link.group(1)}">{title}</a>'
        if re.search(r"in press", item, flags=re.I):
            when = ", in press"
        else:
            ym = re.search(r"\b((?:19|20)\d\d)[a-z]?\.", item)
            when = f" {ym.group(1)}" if ym else ""
        rows.append(f'    <li><p class="latest-meta"><span class="tag">{html.escape(pick["tag"])}</span> <i>{journal}</i>{when}</p>'
                    f'<p class="latest-title">{title}</p></li>')
        if len(rows) == HOME_LATEST:
            break
    return "\n".join(rows)

SCHOLAR_URL = "https://scholar.google.com/citations?user=tdEoWGMAAAAJ&amp;hl=en"


def citation_box() -> str:
    """Total citations and h-index for the top of the Publications page, from
    src/citation-stats.json (updated weekly from OpenAlex by tools/citation_stats.py)."""
    f = ROOT / "src" / "citation-stats.json"
    if not f.exists():
        return ""
    st = json.loads(f.read_text(encoding="utf-8"))
    d = date.fromisoformat(st["updated"])
    when = f"{d.strftime('%b')} {d.day}, {d.year}"
    oa = f'https://openalex.org/authors/{st["openalex_id"]}'
    return (
        '<section class="cite-stats" aria-label="Citations and h-index">\n'
        '  <ul>\n'
        f'    <li><strong>{st["citations"]:,}</strong> citations <span lang="zh-Hant">總引用數</span></li>\n'
        f'    <li><strong>{st["h_index"]}</strong> h-index</li>\n'
        '  </ul>\n'
        f'  <p>Source: <a href="{oa}">OpenAlex</a>, updated {when} · <a href="{SCHOLAR_URL}">Google Scholar profile</a></p>\n'
        '</section>\n'
    )

# Genus names to set in italics in paper titles (with their species epithet and
# abbreviated forms like "V. verviridis"). Add a genus here when a new paper names one.
GENERA = """Actinotrichia Arabidopsis Bangia Bangiadulcis Batrachospermum Compsopogon
Cyanidiococcus Cyanidiofrigus Cyanidioschyzon Cyanidium Dichotomaria Galaxaura Galdieria
Gelidiophycus Halimeda Harveylithon Homoeostrichus Kumanoa Mastocarpus Monoraphidium
Montagnia Ophiocordyceps Peyssonnelia Ramicrusta Scinaia Sporolithon Synechococcus
Synechoccocus Thalassia Tricleocarpa Ulva Virescentia Visia Youngmenphycus""".split()
_NOT_EPITHET = {"sp", "spp", "gen", "et", "nov", "var", "in", "from", "and", "with", "on", "of",
                "to", "the", "at", "a", "as", "by", "across", "along", "within", "is", "are"}
_GENUS_RE = re.compile(r"\b(" + "|".join(sorted(GENERA, key=len, reverse=True)) + r")\b(\s+([a-z][a-z-]+))?")
_ABBR_RE = re.compile(r"\b([A-Z])\.\s([a-z][a-z-]{3,})\b")


def _italicize_text(text: str) -> str:
    seen = set()

    def genus(m):
        seen.add(m.group(1)[0])
        if m.group(3) and m.group(3) not in _NOT_EPITHET:
            return f"<i>{m.group(1)}{m.group(2)}</i>"
        return f"<i>{m.group(1)}</i>" + (m.group(2) or "")

    text = _GENUS_RE.sub(genus, text)

    def abbr(m):
        if m.group(1) in seen and m.group(2) not in _NOT_EPITHET:
            return f"<i>{m.group(0)}</i>"
        return m.group(0)

    return _ABBR_RE.sub(abbr, text)


def italicize_taxa(body: str) -> str:
    """Italicize scientific names in each list item, in text only, never inside tags or existing <i>."""
    def item(m):
        parts = re.split(r"(<[^>]+>)", m.group(0))
        depth, out, buf = 0, [], ""
        for part in parts:
            if part.startswith("<"):
                if buf:
                    out.append(_italicize_text(buf) if depth == 0 else buf)
                    buf = ""
                if re.match(r"<i\b", part):
                    depth += 1
                elif part == "</i>":
                    depth = max(0, depth - 1)
                out.append(part)
            else:
                buf += part
        if buf:
            out.append(_italicize_text(buf) if depth == 0 else buf)
        return "".join(out)
    return re.sub(r"<li\b.*?</li>", item, body, flags=re.S)


def enhance_publications(body: str) -> str:
    # Bold the PI's name in author lists so it stands out when scanning.
    body = re.sub(r"(?<![A-Za-z])Liu SL(\*?)", r"<strong>Liu SL\1</strong>", body)
    body = body.replace("劉少倫", "<strong>劉少倫</strong>")
    # Jump-to-year menu built from the year headings.
    years = re.findall(r'<h2 class="year">([^<]+)</h2>', body)
    links = []
    for y in years:
        anchor = "y" + re.sub(r"[^0-9A-Za-z]", "", y) if re.search(r"\d", y) else "books"
        body = body.replace(f'<h2 class="year">{y}</h2>', f'<h2 class="year" id="{anchor}">{y}</h2>', 1)
        label = y if re.search(r"\d", y) else "Books"
        links.append(f'<li><a href="#{anchor}">{html.escape(label)}</a></li>')
    menu = '<nav class="jump" aria-label="Jump to year"><p>Jump to year:</p><ul>' + "".join(links) + "</ul></nav>"
    body = body.replace("<!--JUMP-->", menu)
    # Citation numbers go right after the opening paragraph; the list itself is not touched.
    lead_end = body.find("</p>") + len("</p>")
    return body[:lead_end] + "\n\n" + citation_box() + body[lead_end:]


def site_stats() -> dict:
    """Counts shown on the home page, taken from the page sources so they stay true."""
    pubs = (ROOT / "src" / "publications.html").read_text(encoding="utf-8")
    journal_part = pubs.split("~Book or Book Chapter~")[0]
    items = re.findall(r"<li>(.*?)</li>", journal_part, flags=re.S)
    papers = [i for i in items if "Liu SL" in i]  # English-language journal papers
    research = (ROOT / "src" / "research.html").read_text(encoding="utf-8")
    taxa = re.search(r'<ul class="taxa">(.*?)</ul>', research, flags=re.S).group(1).count("<li")
    themes = research.count('<section class="theme"')
    outreach = (ROOT / "src" / "outreach.html").read_text(encoding="utf-8")
    out = sum(block.count("<li") for block in re.findall(r'<ul class="outreach">(.*?)</ul>', outreach, flags=re.S))
    return {"papers": len(papers), "taxa": taxa, "themes": themes, "outreach": out}


def build():
    stats = site_stats()
    urls = []
    # Keep each page's previous <lastmod> unless the page itself changed, so
    # Google sees real change dates instead of every page "changed today".
    today = date.today().isoformat()
    old_lastmod = {}
    sm_path = ROOT / "sitemap.xml"
    if sm_path.exists():
        for loc, mod in re.findall(r"<loc>(.*?)</loc><lastmod>(.*?)</lastmod>", sm_path.read_text(encoding="utf-8")):
            old_lastmod[loc] = mod
    lastmods = {}
    for name, label, band_title, desc, lang in PAGES:
        nav = "\n".join(
            f'        <li><a href="{n}.html"{" aria-current=\"page\"" if n == name else ""}>{html.escape(l)}</a></li>'
            for n, l, *_ in PAGES
        )
        band = ""
        if band_title:
            img, sub = BANDS.get(name, (None, ""))
            style = f' style="background-image:url({img})"' if img else ""
            band = (f'<div class="page-title"{style}><div class="inner"><h1>{html.escape(band_title)}</h1>'
                    + (f'<p>{html.escape(sub)}</p>' if sub else "") + '</div></div>\n')
        title = SITE_NAME if name == "index" else f"{band_title} | {SITE_NAME}"
        body = (ROOT / "src" / f"{name}.html").read_text(encoding="utf-8").strip()
        for k, v in stats.items():
            body = body.replace(f"<!--STAT:{k}-->", str(v))
        if name == "publications":
            body = enhance_publications(body)
        if name == "index":
            body = body.replace("<!--LATEST-->", latest_papers())
        if name in ("publications", "index", "research", "culture-collection"):
            body = italicize_taxa(body)
        url = BASE_URL if name == "index" else f"{BASE_URL}{name}.html"
        jsonld = ""
        if name == "index":
            jsonld = '<script type="application/ld+json">' + json.dumps(JSON_LD, ensure_ascii=False) + "</script>\n"
        css_v = hashlib.sha1((ROOT / "assets/style.css").read_bytes()).hexdigest()[:8]
        out = TEMPLATE.format(
            lang=lang, title=html.escape(title), desc=html.escape(desc), url=url, site=html.escape(SITE_NAME),
            og_image=OG_IMAGE, jsonld=jsonld, nav=nav, band=band, body=body, css_v=css_v,
        )
        page_path = ROOT / f"{name}.html"
        unchanged = page_path.exists() and page_path.read_text(encoding="utf-8") == out
        lastmods[url] = old_lastmod.get(url, today) if unchanged else today
        page_path.write_text(out, encoding="utf-8")
        urls.append(url)
        print("wrote", f"{name}.html")
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"  <url><loc>{u}</loc><lastmod>{lastmods[u]}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    print("wrote sitemap.xml")


if __name__ == "__main__":
    build()
