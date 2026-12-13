#!/usr/bin/env python3
"""Fetch Allen's total citations and h-index from OpenAlex for the Publications page.

Google Scholar has no public API and blocks automated reading, so the numbers come from
OpenAlex (openalex.org), a free open index of scholarly papers, through Allen's ORCID.
OpenAlex covers fewer sources than Google Scholar, so its numbers are usually lower; the
page says so and links to both. Writes src/citation-stats.json only when the numbers
changed (the date records when they last changed). Run weekly by
.github/workflows/citation-stats.yml. Standard library only.

    python3 tools/citation_stats.py
"""
from pathlib import Path
from datetime import date
import json
import sys
import time
import urllib.request

ORCID = "0000-0002-4936-0459"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "citation-stats.json"
URL = f"https://api.openalex.org/authors/orcid:{ORCID}"
UA = "algae-lab-website/1.0 (https://shaolunliu.github.io/algae-lab/)"


def main():
    data = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": UA}), timeout=40) as r:
                data = json.load(r)
            break
        except Exception as e:
            print(f"warning: {e}", file=sys.stderr)
            time.sleep(10 * (attempt + 1))
    if not data:
        sys.exit("Could not read OpenAlex; keeping the old numbers.")
    stats = {
        "citations": int(data["cited_by_count"]),
        "h_index": int(data["summary_stats"]["h_index"]),
        "works": int(data["works_count"]),
        "openalex_id": data["id"].rsplit("/", 1)[-1],
    }
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    if {k: old.get(k) for k in stats} == stats:
        print("unchanged", stats)
        return
    # Guard against a bad read: never let the totals drop sharply in one week.
    if old.get("citations") and stats["citations"] < 0.8 * old["citations"]:
        sys.exit(f"Citations fell from {old['citations']} to {stats['citations']}; not updating.")
    stats["updated"] = date.today().isoformat()
    OUT.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print("updated", stats)


if __name__ == "__main__":
    main()
