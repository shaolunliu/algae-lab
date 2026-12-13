#!/usr/bin/env python3
"""Look for papers on Allen's public ORCID record that the website does not list yet.

Run weekly by .github/workflows/orcid-papers.yml. It reads the public ORCID record,
compares it with src/publications.html (by DOI, then by title), and for each paper that
is missing it writes a draft entry into src/publications.html, using Crossref for the
author list, journal, volume and pages. A paper listed on the site as "(In Press)" whose
published version now has a DOI is updated in place. Nothing is published by this
script: the workflow puts the changes on a branch and opens a pull request for Allen.

    python3 tools/orcid_check.py --summary summary.md [--ignore ignore.txt]

Exit status 0 always; prints "changes=yes" or "changes=no" (also written to
$GITHUB_OUTPUT when set). Standard library only.
"""
from pathlib import Path
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ORCID = "0000-0002-4936-0459"
ROOT = Path(__file__).resolve().parent.parent
PUBS = ROOT / "src" / "publications.html"
UA = "algae-lab-website-orcid-check/1.0 (https://shaolunliu.github.io/algae-lab/)"
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"'<>?#&]+", re.I)


def get_json(url, accept="application/json"):
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except Exception as e:  # network hiccup: wait and retry
            if attempt == 2:
                print(f"warning: {url}: {e}", file=sys.stderr)
                return None
            time.sleep(5 * (attempt + 1))


def clean_doi(d):
    return d.strip().lower().rstrip(".,;)").replace("%2f", "/")


def norm_title(t):
    t = html.unescape(re.sub(r"<[^>]+>", " ", t or "")).lower()
    t = re.sub(r"[^a-z0-9一-鿿]+", " ", t)
    return " ".join(t.split())


def similar(a, b):
    if not a or not b:
        return False
    if a == b or (len(a) > 30 and (a in b or b in a)):
        return True
    wa, wb = set(a.split()), set(b.split())
    return len(wa & wb) / max(1, len(wa | wb)) >= 0.8


def site_entries(text):
    """Every <li> of the publication list with its DOIs and title."""
    out = []
    for m in re.finditer(r"<li[^>]*>(.*?)</li>", text, flags=re.S):
        item = m.group(1)
        dois = {clean_doi(d) for d in DOI_RE.findall(urllib.parse.unquote(item))}
        link = re.search(r"<a [^>]*>(.*?)</a>", item, flags=re.S)
        tm = re.search(r"\b(?:19|20)\d\d[a-z]?[.。]\s*(.*?)(?:\s*<i>|。|$)", item, flags=re.S)
        title = link.group(1) if link else (tm.group(1) if tm else item)
        first = re.match(r"\s*([A-Za-z][A-Za-z' -]*?)\s+[A-Z]{1,4}\*?[,.]", re.sub(r"<[^>]+>", "", item))
        year = re.search(r"\b((?:19|20)\d\d)[a-z]?[.。]", item)
        out.append({"start": m.start(), "end": m.end(), "html": m.group(0), "dois": dois,
                    "title": norm_title(title), "in_press": bool(re.search(r"in press", item, re.I)),
                    "first": norm_title(first.group(1)) if first else "", "year": year.group(1) if year else "",
                    "text": re.sub(r"<[^>]+>", "", item)})
    return out


def orcid_works():
    data = get_json(f"https://pub.orcid.org/v3.0/{ORCID}/works")
    if data is None:
        sys.exit("Could not read the ORCID record; try again next week.")
    works = []
    for g in data.get("group", []):
        s = g["work-summary"][0]
        doi = ""
        for e in (s.get("external-ids") or {}).get("external-id", []):
            if e.get("external-id-type") == "doi":
                doi = clean_doi(e.get("external-id-value", ""))
                break
        date = s.get("publication-date") or {}
        works.append({
            "title": ((s.get("title") or {}).get("title") or {}).get("value", ""),
            "journal": (s.get("journal-title") or {}).get("value", ""),
            "year": ((date.get("year") or {}).get("value")) or "",
            "type": s.get("type", ""),
            "doi": doi,
        })
    return works


def initials(given):
    parts = re.split(r"[\s\-.]+", given or "")
    return "".join(p[0].upper() for p in parts if p and p[0].isalpha())


def crossref(doi):
    data = get_json("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/"))
    return data["message"] if data else None


def keep_italics(t):
    t = re.sub(r"<(?!/?i>)[^>]+>", "", t or "")
    return " ".join(t.split())


def format_entry(w, cr):
    """One <li> in the site's style; returns (html, notes)."""
    notes = []
    if cr:
        authors = []
        for a in cr.get("author", []):
            if a.get("family"):
                authors.append(f'{a["family"]} {initials(a.get("given", ""))}'.strip())
            elif a.get("name"):
                authors.append(a["name"])
        year = None
        for k in ("published-print", "published-online", "issued"):
            parts = (cr.get(k) or {}).get("date-parts") or [[None]]
            if parts[0] and parts[0][0]:
                year = parts[0][0]
                break
        year = str(year or w["year"])
        title = keep_italics((cr.get("title") or [w["title"]])[0])
        journal = html.escape((cr.get("container-title") or [w["journal"]])[0] or w["journal"])
        vol = cr.get("volume", "")
        pages = cr.get("page") or cr.get("article-number") or ""
        tail = f" {vol}" if vol else ""
        if cr.get("issue") and vol:
            tail += f"({cr['issue']})"
        if pages:
            tail += f": {pages}"
        if not vol and not pages:
            tail = " (In Press)"
            notes.append("Crossref 還沒有卷期頁碼，先標成 In Press")
        author_text = ", ".join(authors) or "AUTHORS"
    else:
        year, title, journal = w["year"], html.escape(w["title"]), html.escape(w["journal"])
        author_text, tail = "AUTHORS", ""
        notes.append("找不到 Crossref 資料，作者與卷期頁碼要補")
    if "Liu SL" not in author_text:
        notes.append("作者名單裡沒有找到 Liu SL，請確認")
    notes.append("通訊作者的星號 * 要確認")
    link = f'<a href="https://doi.org/{w["doi"]}">{title}</a>' if w["doi"] else title
    end = "" if tail.endswith(")") else "."
    li = f'<li data-home="New paper">{author_text}. {year}. {link}. <i>{journal}</i>{tail}{end}</li>'
    return li, year, notes


def listed_already(cr, title, entries):
    """Same paper listed under an older or shortened title: same year and first author,
    plus the same first page or a similar title."""
    authors = cr.get("author") or []
    first = norm_title(authors[0].get("family", "")) if authors else ""
    years = set()
    for k in ("published-print", "published-online", "issued"):
        parts = (cr.get(k) or {}).get("date-parts") or [[None]]
        if parts[0] and parts[0][0]:
            years.add(str(parts[0][0]))
    page = re.split(r"[-\u2013]", cr.get("page") or cr.get("article-number") or "")[0].strip()
    for e in entries:
        if not first or e["first"] != first or e["year"] not in years:
            continue
        if page and re.search(r"(?<![0-9A-Za-z])" + re.escape(page) + r"(?![0-9])", e["text"]):
            return True
        a, b = title, e["title"]
        if a and b and (a in b or b in a):
            return True
        wa, wb = set(a.split()), set(b.split())
        if len(wa & wb) / max(1, len(wa | wb)) >= 0.3:
            return True
    return False


def insert_entry(text, li, year):
    head = f'<h2 class="year">{year}</h2>\n<ul class="pubs">\n'
    if head in text:
        return text.replace(head, head + "  " + li + "\n", 1)
    # New year block above the first older year (or above the books section).
    for m in re.finditer(r'<h2 class="year"[^>]*>([^<]+)</h2>', text):
        y = re.match(r"\d{4}", m.group(1))
        if not y or int(y.group(0)) < int(year):
            block = f'<h2 class="year">{year}</h2>\n<ul class="pubs">\n  {li}\n</ul>\n\n'
            return text[:m.start()] + block + text[m.start():]
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", required=True)
    ap.add_argument("--ignore", help="file with DOIs or titles to skip, one per line")
    args = ap.parse_args()

    ignore = set()
    if args.ignore and Path(args.ignore).exists():
        for line in Path(args.ignore).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                ignore.add(clean_doi(line) if DOI_RE.match(line) else norm_title(line))
    own_ignore = ROOT / "tools" / "orcid-ignore.txt"
    if own_ignore.exists():
        for line in own_ignore.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                ignore.add(clean_doi(line) if DOI_RE.match(line) else norm_title(line))

    text = PUBS.read_text(encoding="utf-8")
    entries = site_entries(text)
    site_dois = set().union(*(e["dois"] for e in entries))
    added, updated, skipped = [], [], []

    for w in orcid_works():
        if w["type"] not in ("journal-article", "review"):
            continue
        t = norm_title(w["title"])
        if (w["doi"] and w["doi"] in ignore) or t in ignore:
            continue
        if w["doi"] and w["doi"] in site_dois:
            continue
        match = next((e for e in entries if similar(t, e["title"])), None)
        if match:
            if match["in_press"] and w["doi"] and not match["dois"]:
                cr = crossref(w["doi"])
                li, year, notes = format_entry(w, cr)
                if "(In Press)" in li:
                    continue  # still no volume/pages: leave the site entry as it is
                # Keep the site's own author list (with its * marks) and Home-page markers.
                old = match["html"]
                attrs = re.match(r"<li([^>]*)>", old).group(1)
                authors = re.match(r"<li[^>]*>(.*?\.\s*(?:19|20)\d\d[a-z]?\.)", old, flags=re.S)
                new_body = re.sub(r"^<li[^>]*>.*?\.\s*(?:19|20)\d\d[a-z]?\.", "", li, flags=re.S)
                new = f"<li{attrs}>" + (authors.group(1) if authors else "") + new_body
                text = text.replace(old, new, 1)
                updated.append((w, notes))
            continue
        if not w["doi"]:
            continue  # no DOI: usually a meeting abstract or unpublished work
        cr = crossref(w["doi"])
        if cr and listed_already(cr, t, entries):
            continue
        li, year, notes = format_entry(w, cr)
        if not re.match(r"\d{4}$", str(year)):
            skipped.append(w)
            continue
        text = insert_entry(text, li, year)
        added.append((w, year, notes))

    lines = []
    if added:
        lines.append("## 新論文（ORCID 上有、網站還沒有）\n")
        for w, year, notes in added:
            lines.append(f"- **{year}** {w['title']}  \n  {w['journal']}" + (f" · https://doi.org/{w['doi']}" if w['doi'] else ""))
            lines.append("  - 待確認：" + "；".join(notes))
        lines.append("\n加入的論文也會出現在首頁「最新論文」，標籤先寫 New paper；想換成主題標籤或不放首頁，跟 Claude 說一聲即可。\n")
    if updated:
        lines.append("## 已出版、補上卷期頁碼（原本標 In Press）\n")
        for w, notes in updated:
            lines.append(f"- {w['title']} · https://doi.org/{w['doi']}")
    if skipped:
        lines.append("\n## 沒有年份、沒有自動加入\n")
        for w in skipped:
            lines.append(f"- {w['title']}")
    dois = [w["doi"] for w, *_ in added + [(u[0],) for u in updated] if w["doi"]]
    lines.append(f"\n<!-- orcid-dois: {' '.join(dois)} -->")
    titles = [norm_title(w["title"]) for w, *_ in added if not w["doi"]]
    for t in titles:
        lines.append(f"<!-- orcid-title: {t} -->")
    Path(args.summary).write_text("\n".join(lines) + "\n", encoding="utf-8")

    changed = bool(added or updated)
    if changed:
        PUBS.write_text(text, encoding="utf-8")
    flag = "changes=" + ("yes" if changed else "no")
    print(flag)
    print(f"added {len(added)}, updated {len(updated)}, skipped {len(skipped)}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(flag + "\n")


if __name__ == "__main__":
    main()
