#!/usr/bin/env python3
"""Build the lab website.

Each page's body lives in src/<name>.html. This script wraps it in the shared
header, navigation and footer and writes <name>.html at the repo root, which
GitHub Pages serves as is. Standard library only.

    python3 tools/build.py
"""
from pathlib import Path
import html

ROOT = Path(__file__).resolve().parent.parent
SITE_NAME = "藻類分子生態實驗室 Algal Molecular Ecology Lab"

# (file name, nav label, page title shown in the band; None = page has its own hero)
PAGES = [
    ("index", "Home", None),
    ("about", "About", "About"),
    ("publications", "Publications", "Publications"),
    ("culture-collection", "Tung-Hai Algal Lab Culture Collection", "Tung-Hai Algal Lab Culture Collection"),
    ("gallery", "Algae photo gallery", "Algae photo gallery"),
]

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="Algal Molecular Ecology Lab (藻類分子生態實驗室), Department of Life Science, Tunghai University, Taiwan. PI: Shao-Lun Liu (劉少倫).">
<link rel="icon" href="assets/favicon.png">
<link rel="stylesheet" href="assets/style.css">
</head>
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
  <p>Department of Life Science &amp; Center for Ecology and Environment, Tunghai University, Taiwan</p>
</footer>
</body>
</html>
"""


def build():
    for name, label, band_title in PAGES:
        nav = "\n".join(
            f'        <li><a href="{n}.html"{" aria-current=\"page\"" if n == name else ""}>{html.escape(l)}</a></li>'
            for n, l, _ in PAGES
        )
        band = f'<div class="page-title"><h1>{html.escape(band_title)}</h1></div>\n' if band_title else ""
        title = SITE_NAME if name == "index" else f"{SITE_NAME} - {label}"
        body = (ROOT / "src" / f"{name}.html").read_text(encoding="utf-8").strip()
        out = TEMPLATE.format(title=html.escape(title), nav=nav, band=band, body=body)
        (ROOT / f"{name}.html").write_text(out, encoding="utf-8")
        print("wrote", f"{name}.html")


if __name__ == "__main__":
    build()
