#!/usr/bin/env python3
"""Check every outside link on the website and report the ones that no longer work.

Run monthly by .github/workflows/check-links.yml. Reads the links in src/*.html, opens
each one, and writes a Markdown report. A link counts as broken only when the site
answers "not found" (404 or 410) or the address no longer exists (no such host, refused
connection), twice in a row. Many publishers turn away automated checks (403, 429,
timeouts); those are listed separately as "could not check", not as broken.

    python3 tools/check_links.py --report report.md

Prints "broken=N" (also written to $GITHUB_OUTPUT when set). Standard library only.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
import html
import json
import os
import re
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36 algae-lab-link-check")
PAGE_NAMES = {
    "index": "首頁 Home", "research": "研究 Research", "publications": "著作 Publications",
    "outreach": "科普 Outreach", "culture-collection": "藻種庫 Culture collection",
    "gallery": "相簿 Gallery", "about": "成員 Members",
}


def collect():
    links = {}
    for page in sorted((ROOT / "src").glob("*.html")):
        text = page.read_text(encoding="utf-8")
        for m in re.finditer(r'<a\s[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', text, flags=re.S):
            url = html.unescape(m.group(1))
            label = " ".join(html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).split())
            links.setdefault(url, []).append((page.stem, label[:90]))
    return links


def probe(url):
    """Return ('ok'|'broken'|'unknown', detail)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/pdf,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            r.read(512)
            return "ok", str(r.status)
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return "broken", f"HTTP {e.code}"
        return "unknown", f"HTTP {e.code}"
    except urllib.error.URLError as e:
        reason = e.reason
        if isinstance(reason, socket.gaierror):
            return "broken", "網址的主機已不存在 (DNS)"
        if isinstance(reason, ConnectionRefusedError):
            return "broken", "連線被拒"
        if isinstance(reason, (ssl.SSLError, ssl.CertificateError)):
            return "unknown", "憑證問題"
        return "unknown", str(reason)[:80]
    except (TimeoutError, socket.timeout):
        return "unknown", "逾時"
    except Exception as e:  # anything else: don't call it broken
        return "unknown", type(e).__name__


DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"'<>?#&]+")


def doi_exists(url):
    """Publishers often refuse automated visits. When the address holds a DOI, ask the DOI
    registry whether that DOI exists: True / False, or None when it can't tell."""
    m = DOI_RE.search(urllib.parse.unquote(url))
    if not m:
        return None
    doi = m.group(0).rstrip(".,;)")
    # A publisher address may carry extra path parts after the DOI (".../ycae151/7915400"),
    # so also try the DOI with trailing parts removed.
    parts = doi.split("/")
    answers = []
    for n in range(len(parts), 1, -1):
        api = "https://doi.org/api/handles/" + urllib.parse.quote("/".join(parts[:n]), safe="/")
        try:
            with urllib.request.urlopen(urllib.request.Request(api, headers={"User-Agent": UA}), timeout=30) as r:
                if json.load(r).get("responseCode") == 1:
                    return True
                answers.append(False)
        except urllib.error.HTTPError as e:
            answers.append(False if e.code == 404 else None)
        except Exception:
            answers.append(None)
    return False if answers and all(a is False for a in answers) else None


def check(url):
    state, detail = probe(url)
    if state == "unknown":
        found = doi_exists(url)
        if found is True:
            return url, "ok", "DOI 有效（出版社擋自動檢查）"
        if found is False:
            return url, "broken", "DOI 不存在"
    if state == "broken":  # confirm once more before reporting
        time.sleep(10)
        state, detail = probe(url)
    return url, state, detail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True)
    args = ap.parse_args()
    links = collect()
    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(check, links))
    for url, state, detail in results:
        if state != "ok":
            print(f"{state}\t{detail}\t{url}")
    broken = [r for r in results if r[1] == "broken"]
    unknown = [r for r in results if r[1] == "unknown"]

    def where(url):
        return "；".join(f"{PAGE_NAMES.get(p, p)}「{label}」" for p, label in links[url])

    out = [f"共檢查 {len(results)} 個外部連結：失效 {len(broken)} 個，無法確認 {len(unknown)} 個。\n"]
    if broken:
        out.append("## 失效的連結\n")
        for url, _, detail in broken:
            out.append(f"- {where(url)}  \n  {url} （{detail}）")
    if unknown:
        hosts = {}
        for url, _, detail in unknown:
            hosts.setdefault(urllib.parse.urlsplit(url).hostname or url, []).append((url, detail))
        out.append("\n<details><summary>無法確認的連結（網站拒絕自動檢查，不代表失效）</summary>\n")
        for host, items in sorted(hosts.items(), key=lambda kv: -len(kv[1])):
            out.append(f"- **{host}**：{len(items)} 個（{items[0][1]}）")
            for url, detail in items[:3]:
                out.append(f"  - {url}")
            if len(items) > 3:
                out.append(f"  - 另外 {len(items) - 3} 個")
        out.append("\n</details>")
    Path(args.report).write_text("\n".join(out) + "\n", encoding="utf-8")
    flag = f"broken={len(broken)}"
    print(flag, f"unknown={len(unknown)}", f"total={len(results)}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(flag + "\n")


if __name__ == "__main__":
    main()
