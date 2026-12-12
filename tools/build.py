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
     "劉少倫的科普文章、專家意見與媒體受訪：藻礁、藍碳、外來藻類、環境DNA。Popular-science writing and media work by Shao-Lun (Allen) Liu.", "zh-Hant"),
    ("culture-collection", "Culture Collection", "Tung-Hai Algal Lab Culture Collection",
     "Tung-Hai Algal Lab (THAL) culture collection of Cyanidiales and other microalgae from geothermal areas of the West Pacific Island Chain.", "en"),
    ("gallery", "Gallery", "Algae photo gallery",
     "Algae photo gallery of the Algal Molecular Ecology Lab, Tunghai University.", "en"),
    ("about", "Members 成員", "About",
     "About the Algal Molecular Ecology Lab, Tunghai University: research focus on red algae and current lab members.", "en"),
]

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
    <nav class="site-nav" aria-label="Main">
      <ul>
{nav}
      </ul>
    </nav>
  </div>
</header>
{band}<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="inner">
    <p>Department of Life Science &amp; Center for Ecology and Environment, Tunghai University, Taiwan</p>
    <p>Contact: shaolunliu(at)thu.edu.tw · shaolunliu(at)gmail.com</p>
    <p><a href="https://orcid.org/0000-0002-4936-0459">ORCID</a> · <a href="https://scholar.google.com/citations?user=tdEoWGMAAAAJ&amp;hl=en">Google Scholar</a> · <a href="outreach.html">科普與媒體</a></p>
  </div>
</footer>
</body>
</html>
"""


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
    return body.replace("<!--JUMP-->", menu)


def build():
    urls = []
    for name, label, band_title, desc, lang in PAGES:
        nav = "\n".join(
            f'        <li><a href="{n}.html"{" aria-current=\"page\"" if n == name else ""}>{html.escape(l)}</a></li>'
            for n, l, *_ in PAGES
        )
        band = f'<div class="page-title"><h1>{html.escape(band_title)}</h1></div>\n' if band_title else ""
        title = SITE_NAME if name == "index" else f"{band_title} | {SITE_NAME}"
        body = (ROOT / "src" / f"{name}.html").read_text(encoding="utf-8").strip()
        if name == "publications":
            body = enhance_publications(body)
        url = BASE_URL if name == "index" else f"{BASE_URL}{name}.html"
        jsonld = ""
        if name == "index":
            jsonld = '<script type="application/ld+json">' + json.dumps(JSON_LD, ensure_ascii=False) + "</script>\n"
        css_v = hashlib.sha1((ROOT / "assets/style.css").read_bytes()).hexdigest()[:8]
        out = TEMPLATE.format(
            lang=lang, title=html.escape(title), desc=html.escape(desc), url=url, site=html.escape(SITE_NAME),
            og_image=OG_IMAGE, jsonld=jsonld, nav=nav, band=band, body=body, css_v=css_v,
        )
        (ROOT / f"{name}.html").write_text(out, encoding="utf-8")
        urls.append(url)
        print("wrote", f"{name}.html")
    today = date.today().isoformat()
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    print("wrote sitemap.xml")


if __name__ == "__main__":
    build()
