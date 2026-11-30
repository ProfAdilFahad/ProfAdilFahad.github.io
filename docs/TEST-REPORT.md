# Test Report — Academic Website V6

Date: 30 November 2026 · Build: 36 HTML pages (18 English + 18 Arabic) + 404 page · 30 indexable URLs in the sitemap.

All tests ran against the generated site on a local server. Tests that need the public URL (Google
PageSpeed Insights, Rich Results Test, Search Console) must be repeated after publishing. See
[LAUNCH-CHECKLIST.md](LAUNCH-CHECKLIST.md).

## 1. Responsive, RTL/LTR and no-JavaScript test (`tools/browser_test.cjs`)

Microsoft Edge (Chromium) with device emulation. Every page (37) × 7 devices × JavaScript **on and off** = 518 page checks, plus 14 mobile-menu checks and 4 publication-filter checks (**538 total**).

| Device emulated | Viewport | Result |
|---|---|---|
| iPhone SE | 375×667 @2x | ✅ pass |
| iPhone 15 | 393×852 @3x | ✅ pass |
| Samsung Galaxy S20 (Android) | 360×800 @3x | ✅ pass |
| Google Pixel 7 (Android) | 412×915 @2.6x | ✅ pass |
| iPad Air | 820×1180 @2x | ✅ pass |
| Laptop | 1366×768 | ✅ pass |
| Desktop | 1920×1080 | ✅ pass |

Checked on every page and device:
- No horizontal scrolling (document width ≤ viewport).
- **Main content visible with JavaScript disabled.** This fixes the V5 problem where content disappeared: V6 pages are plain HTML, and no CSS hides `<main>`.
- Exactly one `<h1>`; correct `lang`/`dir` (`en`/`ltr`, `ar`/`rtl`).
- Logo and photo load (WebP with JPEG/PNG fallback).
- Phones: collapsible menu shown; desktop menu and sidebar hidden; profile photo centred; menu opens and shows all 13 sections, also without JavaScript (native `<details>`).
- Tablet/desktop: sidebar on the **left** in English and on the **right** in Arabic.
- Language button links to the **same page** in the other language (e.g. `/publications/x/` ↔ `/ar/publications/x/`).
- No touch targets smaller than 24 px (main menus are ≥ 44 px).
- No JavaScript errors.

Publication tools: title search "SCADA" → 2, journal search "IEEE" → 2, area filter `?area=ai-ml` → 2, sort oldest-first → 2014 first. ✅

Note: real iPhone/Android hardware was not available. The emulation uses each device's viewport, pixel ratio, touch and user agent with the Chromium engine. Safari on iOS uses WebKit, so a quick manual look on a real iPhone after launch is recommended.

## 2. Lighthouse 12 (local server)

| Page | Mobile perf | Desktop perf | Accessibility | Best practices | SEO |
|---|---|---|---|---|---|
| `/` | 99 | 100 | 100 | 100 | 100 |
| `/ar/` | 92 | 100 | 100 | 100 | 100 |
| `/publications/` | 97 | 100 | 100 | 100 | 100 |
| `/ar/publications/` | 99 | 100 | 100 | 100 | 100 |
| `/publications/<paper>/` | 98 | 100 | 100 | 100 | 100 |
| `/cv/` | 100 | 100 | 100 | 100 | 100 |

Core Web Vitals (mobile, simulated slow 4G): LCP 1.0–1.4 s, CLS 0, TBT ≤ 340 ms.
The remaining Lighthouse suggestions (text compression, cache lifetime) concern the local test
server. GitHub Pages serves gzip/brotli with caching, so production scores should be the same or better.

## 3. SEO and technical checks (`tools/check_site.py --external`) — 0 errors

- Unique `<title>` and meta description on every page (≤ 160 characters for the main pages).
- Canonical URL on every indexable page, matching its sitemap entry.
- `hreflang` en / ar / x-default on every indexable page, each pointing to an existing page.
- Open Graph and Twitter card tags on every page. Favicon, apple-touch-icon and web manifest present.
- JSON-LD parses on every page: `WebSite`, `ProfilePage` + `Person` (name in both languages,
  title, university, photo, alma maters, research areas, `sameAs` profiles), `AboutPage`, `ContactPage`,
  `CollectionPage`, `ScholarlyArticle` per paper, `BreadcrumbList`. `Dataset` and `SoftwareSourceCode` are
  generated automatically once real entries exist.
- Google Scholar tags (`citation_title`, one `citation_author` per author, date, journal, volume,
  issue, first/last page, DOI) on each English paper page.
- `sitemap.xml`: 30 URLs, each with hreflang alternates. `robots.txt` allows everything and references the sitemap.
- No broken internal links or missing assets. No `http://` resources.
- Empty sections (Projects, Datasets, Source Code) are `noindex` and left out of the sitemap, so no thin
  pages get indexed. They switch to indexable automatically when content is added.
- External links: `bu.edu.sa`, the DOIs and IEEE Xplore respond normally. ScienceDirect, Wiley and ResearchGate
  return 403 to automated checkers (bot protection), so they were verified manually. All five DOIs resolve
  to the publisher records listed in Crossref. **The Google Scholar profile link was not checked automatically**
  (Google Scholar forbids it) and must be confirmed by the owner in a browser.

## 4. Content verification

- All five publications were checked against Crossref: authors, venue, volume, issue, pages, date and DOI.
  Three publisher URLs from earlier drafts were corrected to the URLs Crossref registers.
- Only one abstract is reproduced: the CC BY 4.0 open-access paper (Computational Intelligence and Neuroscience, 2022), with its licence stated.
- No information was added beyond V5 and the verified bibliographic records.

## 5. Still to do after publishing (owner)
- [ ] PageSpeed Insights on the live URL: https://pagespeed.web.dev
- [ ] Rich Results Test / Schema validator on the live home page and one paper page.
- [ ] Search Console and Bing setup, plus Google Scholar homepage link ([LAUNCH-CHECKLIST.md](LAUNCH-CHECKLIST.md)).
- [ ] Quick manual check on a real iPhone and Android phone.

## 6. Live site verification — https://profadilfahad.github.io (30 Nov 2026)

- Deployed via GitHub Actions ("Build and deploy website" ✅). Pages source = GitHub Actions.
- All pages return 200; unknown URLs return the custom 404 page (HTTP 404).
- `http://` redirects to `https://` (301). HTTPS is active.
- `sitemap.xml` lists 30 URLs on `https://profadilfahad.github.io/`; `robots.txt` references it.
- Browser test against the live site: **538/538 checks passed** (7 devices × JavaScript on/off).
- Lighthouse on the live site (mobile): `/` 98 · `/ar/` 100 · `/publications/` 100 performance;
  100 accessibility, 100 best practices, 100 SEO on all three; LCP 1.0–1.3 s.

## 7. Publication import from Google Scholar (1 Dec 2026)

- Google Scholar BibTeX export: 47 records → **30 new publications added** (35 in total). Each was checked
  against Crossref, and DOI, venue, volume, issue, pages, date, full author list and publisher URL come from the
  Crossref record. Two 2024 papers have no DOI registered (IJCNIS, IJASCA) and use the export data.
- Not imported (data-quality problems in the Scholar profile): 6 junk/misattributed records (journal table-of-contents
  text, a conference committee list, "Publications for Albert Zomaya", *Latent Dirichlet Allocation* by Blei et al.),
  2 incomplete duplicates, 4 chapters of the *SCADA Security* book (the book itself is listed), and 1 retracted article
  (Heliyon 2024).
- Corrections against Crossref: SCADA encyclopedia chapter 2016 (not 1999), TIFS paper 2016, kNNVWC → IEEE TKDE 2016,
  IOP paper → conference.
- Abstracts reproduced only for Creative Commons open-access articles (MDPI ×3, Springer IJCIS).
- Rebuild: 96 pages, 90 indexable; `check_site.py` 0 errors; browser test 1,378/1,378 checks passed.
