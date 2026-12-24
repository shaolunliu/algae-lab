# Algae Molecular Ecology Lab website — maintenance notes

Website of the 藻類分子生態實驗室 Algal Molecular Ecology Lab (PI: 劉少倫 Shao-Lun "Allen" Liu,
Department of Life Science, Tunghai University). It replaces the old Google Sites site
(sites.google.com/view/algae-molecular-ecology-lab). The content was copied from that site in
December 2026; Allen asked that Claude maintain the site from now on.

## How the site is built

- Plain static HTML, served by GitHub Pages from the `main` branch, repository root.
  `.nojekyll` is there so GitHub serves files as is (no Jekyll).
- Page bodies live in `src/<page>.html`. `tools/build.py` (Python 3, standard library only) wraps
  each body in the shared header, navigation and footer and writes `<page>.html` at the root.
- **Never edit the root `*.html` files by hand.** Edit `src/`, run `python3 tools/build.py`,
  and commit both `src/` and the generated root files.
- The navigation list, page titles and the footer text are in `tools/build.py` (`PAGES`, `TEMPLATE`).
- Styles: `assets/style.css`. Logo and favicon: `assets/logo-192.png`, `assets/favicon.png`
  (made from `images/old-site/home/home-01-logo.png`).

Pages: `index` (Home), `research` (five research themes + new taxa), `publications`,
`outreach` (科普與媒體: popular-science articles, expert comments, interviews), `culture-collection`
(Tung-Hai Algal Lab Culture Collection), `gallery` (Algae photo gallery), `about` (Members).

`tools/build.py` also: bolds "Liu SL"/劉少倫 in the publication list, adds a year ids and the
"Jump to year" menu at the `<!--JUMP-->` placeholder in `src/publications.html`, writes canonical,
Open Graph/Twitter sharing tags, a JSON-LD Person record on the Home page (ORCID + Google Scholar),
and `sitemap.xml` (each page keeps its old `lastmod` unless its generated HTML changed). Change `BASE_URL` there if the site moves to another address.

## Rules for content

- Do not invent research content, numbers, members or papers. Use only what Allen gives or what
  is already on the site. If something is missing, ask Allen or leave it out.
- Keep the English and Chinese text as Allen wrote it. For any Chinese text, use Taiwanese wording.
- Emails are written as `name(at)domain` to reduce spam. Allen wants both the school address
  (shaolunliu(at)thu.edu.tw) and the Gmail address (shaolunliu(at)gmail.com) listed as lab contacts.
- Accessibility is required (Allen's rule): large text (base 19–20px), high contrast,
  colour-blind-safe colours, and never use colour alone to carry meaning (links stay underlined;
  the current page in the nav is bold and underlined). Any new figure must follow the same rule.
- Every image needs a meaningful `alt` text.

## Outreach (科普) page rules

- Each item is: date + venue tag, the original title linked to the original page, and a short
  summary written in our own words. Never copy the full text of an article published by another
  outlet, and never post unpublished drafts.
- Only list pieces whose publication can be checked (a live link on the outlet's own site).
  Three summaries (人社簡訊 2024, 海洋教育電子報 2022, MiTalkzine 2018 硫磺泉) were written from the
  titles only because the PDFs could not be read; ask Allen to check them.
- New papers on the Research page: link "Key papers" to the same URLs as `publications.html`.

## Automatic updates (GitHub Actions, added 2026-12-13)

- **Build and publish** (`.github/workflows/build.yml`): every push to `main` runs
  `tools/build.py`, commits the generated root pages back to `main` if they changed
  ("自動建置網頁"), and pushes `main` to `gh-pages`. So after editing `src/` you only need to
  push `main`; running the build locally first is still fine and keeps diffs readable.
  Pull from `main` before working, because the bot may have added a commit.
- **Allen's rule (2026-12-13): automation must not change his publication list.** Every
  existing entry in `src/publications.html` stays exactly as he wrote it (text, order, italics).
  Scripts only read it; the ORCID check may only add new `<li>` lines, through a PR he approves.
- **Home "Latest papers"** is read from `src/publications.html`. `src/home-latest.json` lists which
  papers to show (a piece of the title as `match`), in display order, the tag beside each and
  optional shorter `title` / `journal` for the Home page. The first 5 are shown. Do not hand-edit
  the list in `src/index.html` (`<!--LATEST-->`).
- **Weekly ORCID check** (`.github/workflows/orcid-papers.yml`, Mondays 09:00 Taiwan):
  `tools/orcid_check.py` compares Allen's public ORCID record (0000-0002-4936-0459) with the
  publication list, drafts missing papers from Crossref (added at the top of their year, and at the
  top of `src/home-latest.json` with tag "New paper"), never touches existing entries (an
  "(In Press)" entry stays as Allen wrote it), and opens a pull request from
  `auto/orcid-new-papers`. Allen must merge it; nothing is published automatically. A PR he
  closes without merging marks those DOIs as turned down (read from the PR body), and
  `tools/orcid-ignore.txt` can list more DOIs or titles to skip. The draft has no `*` for the
  corresponding author: check it.
- **Monthly link check** (`.github/workflows/check-links.yml`, 1st of the month):
  `tools/check_links.py` opens every outside link in `src/*.html`; 404/410/no-such-host
  (twice) count as broken and go into an issue labelled `broken-links` that mentions Allen.
  403/429/timeouts are listed as "could not check" only.
- Scheduled workflows run only from the default branch, which is still `old-site-photos`, so
  copies of `orcid-papers.yml` and `check-links.yml` are also committed there. Keep both
  copies the same, or ask Allen to make `main` the default branch (Settings > General).

## Security settings (checked 2026-12-19)

- Secret scanning and push protection are on. `.github/dependabot.yml` (on `main` and on
  `old-site-photos`) has Dependabot open weekly pull requests for newer GitHub Actions versions;
  merge them only when Allen says so.
- This session cannot change repository settings (branch protection, Dependabot alerts and
  security updates, default branch): those are for Allen in GitHub Settings.
- Workflows keep `permissions` to what each needs; the site loads no outside scripts, fonts or frames.

## Common edits

- **Add a paper:** usually the weekly ORCID pull request does this. By hand: in
  `src/publications.html`, add an `<li>` at the top of the right year's `<ul class="pubs">`
  (add it to `src/home-latest.json` to show it on the Home page) (add a new `<h2 class="year">` block for a new year, above the older years).
  Follow the existing format: authors (corresponding author with `*`), year, linked title,
  journal volume: pages. Mark popular-science pieces with (科普文章) as the old site did.
- **Lab members:** `src/about.html`, list `Current Lab Members`.
- **Culture strains:** `src/culture-collection.html`, one `<li>` per strain card.
- **New photo:** put it under `images/` (resize to at most ~1600 px wide first), then reference it
  from the page in `src/`.

## Photos

- `images/old-site/` holds the 29 photos taken from the old Google Sites site. `images/old-site/INDEX.md`
  lists each photo's source page and caption. None of them are the original files: Google Sites only
  served copies up to 1280 px wide. If Allen provides originals, replace the files with the same names.
- The 12 field photos on the Publications page had no captions on the old site; their `alt` texts
  were written from what the pictures show and have not been checked by Allen.

## Known gaps (as of 2026-12-12)

- The old site's page-header banner photos (Home divers, Publications intertidal, Culture Collection
  rock wall, About/Gallery coral reef) were CSS backgrounds and were not saved; the new site uses a
  plain title band instead, and the Home hero uses `home-07-intertidal-survey-divers.jpg`.
- The Visia morganiae title was updated to "pseudocryptic" (accepted version) at Allen's request on 2026-12-12.
- Older paper links used to point to PDFs on the old server (`algae.thu.edu.tw/lab/publications/`).
  On 2026-12-20 Allen asked to stop linking there: they now go to each paper's DOI or the journal's own
  page (only the href changed). The two MiTalkzine pieces (2018) have no outlet page, so at Allen's
  request their PDFs (from his Google Drive) are in `papers/` and the titles link there.
- No custom domain is set up.

## Publishing

GitHub Pages serves the `gh-pages` branch (pushing that branch is what switched Pages on, because
this session could not change repository settings). Work on `main`, then publish with:

    python3 tools/build.py
    git add -A && git commit -m "..."
    git push origin main

The build workflow then copies `main` to `gh-pages`. If it ever fails, `git push origin main:gh-pages`
still publishes by hand.

If Allen later switches Pages to serve `main` in Settings > Pages, the `main:gh-pages` push is no
longer needed. Live site: https://shaolunliu.github.io/algae-lab/

### Citation numbers on Publications
- `tools/citation_stats.py` reads total citations and h-index from OpenAlex (by ORCID) and writes `src/citation-stats.json`; it refuses a drop of more than 20%.
- `.github/workflows/citation-stats.yml` runs it every Monday 01:30 UTC, rebuilds and publishes. A copy lives on the default branch `old-site-photos` so the schedule fires.
- `build.py` `citation_box()` puts the numbers under the Publications lead paragraph, with one source line. Keep site text short: Allen asked for concise, no explanatory filler (2026-12-13).

### Google Search Console
- `googleff15640fe49af2b4.html` at the repo root verifies the site in Allen's Search Console (2026-12-13). Never delete or rename it. The sitemap to submit is `sitemap.xml`.

- Scientific names in paper titles are italicized at build time (`GENERA` in `tools/build.py`), on Publications, Home, Research and the paper list on Culture collection (added 2026-12-24 when Allen asked that every scientific name on the site be italic). Write new names in `src/` as `<i>…</i>`; higher ranks (order, family, class) stay roman. When a new paper names a genus not in that list, add it there.
- No robots.txt here on purpose: on a project site Google only reads `https://shaolunliu.github.io/robots.txt` (the host root), so a `robots.txt` in this repo would be ignored. Submit the sitemap in Search Console instead.
