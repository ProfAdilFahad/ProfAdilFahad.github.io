# Academic Website V6 — Prof. Adil Fahad Alorabi

Bilingual (English / العربية), SEO-ready personal academic website, generated as static HTML and
published free of charge with **GitHub Pages**.

- English pages: `/`, `/about/`, `/publications/` …  Arabic pages: `/ar/`, `/ar/about/`, `/ar/publications/` …
- Every page has its own URL, title, description, canonical URL, hreflang pair, Open Graph tags and
  schema.org structured data. Each publication has its own page with Google Scholar `citation_*` tags,
  a formatted citation and a BibTeX file.
- All content lives in a few JSON files in `content/`. You never edit HTML.
- Pages work without JavaScript. JavaScript only adds publication search/filter and copy buttons.

---

## 1. Folder structure

```
content/                 ← EDIT THESE
  site.json              name, titles, email, phone, academic profile links, metrics, verification codes
  profile.json           biography, education, research interests, teaching, supervision, CV, activities
  publications.json      publications (one entry per paper)
  projects.json          research projects
  datasets/<slug>.json   one file per dataset (copy datasets/_TEMPLATE.json)
  code.json              source-code repositories
  news.json              news & achievements on the home page
  verification/          Google / Bing verification files (copied to the site root)
assets/
  css/style.css          shared design (LTR + RTL)
  js/main.js             small progressive-enhancement script
  images/                logo, photo (WebP + JPEG/PNG), favicons
  documents/             CV PDFs, paper PDFs (only if you hold the right to share them)
tools/
  build.py               generator: content/ → _site/
  check_site.py          SEO / link / structured-data checker
  import_bibtex.py       import publications from a BibTeX export
  browser_test.cjs       optional responsive / no-JS browser test (needs Node + puppeteer-core)
.github/workflows/deploy.yml   builds and publishes the site on every push
favicon.ico
docs/                    test report and launch checklist
```

`_site/` is the generated website. It is rebuilt automatically and is not committed.

## 2. Preview on your computer

Requires Python 3.9+ (no extra packages).

```bash
python tools/build.py --serve
```

Open http://localhost:8000. To check the result before publishing:

```bash
python tools/check_site.py            # titles, descriptions, canonical, hreflang, JSON-LD, links
python tools/check_site.py --external # also tests external links (DOI, publishers …)
```

## 3. Publish with GitHub Pages (one-time setup, by the site owner)

The repository, the website and all admin accounts must belong to the site owner.

1. Sign in to **your own** GitHub account (create one at https://github.com/signup if needed).
2. Create a new **public** repository named exactly `USERNAME.github.io`, replacing USERNAME with your
   GitHub username (for example `adilfahad.github.io`). Leave "Add a README" unticked.
3. Upload this folder:
   - **Without Git:** on the empty repository page click *uploading an existing file*, drag in every
     file and folder in this project (including `.github`), then click *Commit changes*.
     (Windows hides folders starting with a dot; GitHub Desktop is easier, see the next option.)
   - **With GitHub Desktop** (recommended): *File → Add local repository* → choose this folder →
     *Publish repository*. Untick "Keep this code private".
   - **With the command line:**
     ```bash
     git remote add origin https://github.com/USERNAME/USERNAME.github.io.git
     git push -u origin main
     ```
4. In the repository go to **Settings → Pages → Build and deployment → Source** and choose
   **GitHub Actions**. (This project builds the HTML from `content/`, so Actions is used instead of
   "Deploy from a branch". The workflow file is already included.)
5. Open the **Actions** tab and wait for "Build and deploy website" to turn green (about 1 minute).
   If it is not running, click it and then *Run workflow*.
6. Back in **Settings → Pages**, tick **Enforce HTTPS** (on by default for `github.io`).
7. Visit `https://USERNAME.github.io/` and `https://USERNAME.github.io/ar/`.

Each later push to `main`, including edits made on github.com, rebuilds and republishes the site
automatically. The correct site address is filled in by the workflow, so you do not need to edit
`base_url`. Set it in `content/site.json` only for local builds that need real URLs.

### Custom domain (later)

1. Buy a domain (e.g. `adilfahad.com`) and create DNS records at your registrar:
   `A` records for `@` → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`,
   and a `CNAME` record for `www` → `USERNAME.github.io`.
2. Settings → Pages → *Custom domain* → enter the domain → Save → tick *Enforce HTTPS* when offered.
3. Re-run the workflow. Canonical URLs, sitemap and structured data switch to the new domain
   automatically. Add the new domain as another property in Google Search Console.

## 4. Updating content

Edit the JSON files directly on github.com (open the file → pencil icon → *Commit changes*) or locally
in any text editor (VS Code recommended: it highlights JSON errors). The site rebuilds after every commit.
If the build fails, the Actions tab shows the line with the error. The live site keeps the previous
version until a build succeeds.

Text that has two languages is written as `{ "en": "English text", "ar": "النص العربي" }`.

### Add a publication
Add an object to the `publications` list in `content/publications.json` (the `//` notes below are explanations only; JSON does not allow comments, so leave them out):

```json
{
  "type": "journal",                       // journal | conference | chapter | book | other
  "title": "Paper title",
  "authors": ["Adil Fahad", "Co Author"],  // exact order; your name is bolded automatically
  "year": 2026,
  "date": "2026-03",                       // optional, YYYY-MM or YYYY-MM-DD
  "venue": "Journal or conference name",
  "volume": "12", "issue": "3", "pages": "101-115",
  "publisher": "IEEE",
  "doi": "10.xxxx/xxxxx",
  "url": "https://publisher.page/of/the/article",
  "abstract": "Only if you may republish it (e.g. open access CC BY) — otherwise leave empty",
  "abstract_source": "e.g. Open access article under CC BY 4.0.",
  "keywords": ["intrusion detection", "SCADA"],
  "areas": ["cybersecurity-ics"],          // ids from profile.json › research_interests
  "selected": true,                         // show in Selected Publications
  "citations": { "count": 10, "as_of": "Jan 2027" },
  "pdf": "assets/documents/papers/my-paper.pdf",   // optional, see note
  "dataset": "dataset-slug-or-URL",
  "code": "https://github.com/…"
}
```

Optional: `"slug"` fixes the page URL (otherwise generated from the title); `"bibtex"` overrides
the generated BibTeX; `"article_number"` for journals without page numbers.

**Many papers at once:** export BibTeX from Google Scholar (profile → tick articles → *Export → BibTeX*)
or from Scopus/ORCID, then:

```bash
python tools/import_bibtex.py citations.bib           # preview
python tools/import_bibtex.py citations.bib --write   # add the new ones
```

Then add the DOI, publisher URL and research areas to each imported entry (Scholar exports omit them).
Do not scrape Google Scholar automatically. Use exports only.

Records you never want on the site (retracted papers, misattributed or junk Scholar records) are listed in
`excluded_titles` / `excluded_title_prefixes` at the top of `content/publications.json`. The importer always skips
them, and any title starting with "RETRACTED" is skipped automatically.

**PDFs:** upload a PDF only if the publisher's policy or licence allows it (author accepted manuscript,
open access). Use text-based (searchable) PDFs whose first page shows the title and authors. The PDF
link and `citation_pdf_url` are added only when the file exists.

### Add a dataset (CIC-style page)
1. Copy `content/datasets/_TEMPLATE.json` to `content/datasets/<your-slug>.json`.
2. Fill in the sections and delete any you do not need: overview, motivation, contributions,
   collection methodology, architecture (with diagram), distribution, features, descriptive statistics,
   benchmark results, downloads (e.g. Zenodo with DOI), source code, citation, licence, version history.
3. Put images under `assets/images/datasets/`.
4. In the related publication set `"dataset": "<your-slug>"`.

The Datasets section is hidden from search engines while it is empty. It becomes indexable, and
`Dataset` structured data is added, as soon as the first real dataset is published.

### Add a research project / source code / news
- Projects: add an entry to `projects` in `content/projects.json` (see `_example` in the file).
- Code: add to `repositories` in `content/code.json`.
- News: add to `news` in `content/news.json` (`date`, `text`, optional `url`). The newest 8 appear on the home page.

### Biography, education, CV, teaching, supervision, activities
All in `content/profile.json`. To offer a CV download, save the PDFs as
`assets/documents/cv-adil-fahad-alorabi-en.pdf` and `…-ar.pdf`. A download button then appears on the CV page.
Supervised theses can be listed under `supervision.theses`.

### Academic profile links (Google Scholar, ORCID, Scopus, Web of Science, ResearchGate, GitHub …)
In `content/site.json → profiles`, paste the URL for each profile. Empty URLs are hidden. Every
filled URL is shown on the site and added to the `sameAs` list in the structured data.

### Photo / logo
Replace `assets/images/adil-fahad-alorabi.jpg` and `.webp` (square, about 512×512) and keep the file names.

### Metrics (citations, h-index)
`content/site.json → metrics`. Update the numbers and the "snapshot" note together.

### Phone number
The mobile number shown in V5 is kept on the Contact page. To remove it, set `"phone": ""` in `site.json`.

## 5. Search engines and Google Scholar (owner's accounts)

Full step-by-step checklist: **[docs/LAUNCH-CHECKLIST.md](docs/LAUNCH-CHECKLIST.md)**.
In short: verify the site in Google Search Console and Bing Webmaster Tools, submit
`https://USERNAME.github.io/sitemap.xml`, request indexing of the home and publication pages, and put
the site URL in the *Homepage* field of your Google Scholar profile.

## 6. Fonts, security and privacy

- Arabic text uses **Tajawal** (designed by Boutros Fonts), self-hosted from `assets/fonts/` under the
  SIL Open Font License 1.1 (`assets/fonts/Tajawal-OFL.txt`), so it looks the same on every device. English uses
  Century Gothic with Avenir Next / Segoe UI / Arial fallbacks (system fonts, no files shipped).
  Proprietary fonts (for example a news channel's corporate font) must not be copied into the site.
- No passwords, API keys or tracking scripts are in the repository. All resources load over HTTPS.
- Never commit private documents. Everything in this repository is public.

## 7. Tests

See **[docs/TEST-REPORT.md](docs/TEST-REPORT.md)**. To rerun:

```bash
python tools/build.py && python tools/check_site.py --external
# optional browser test (Edge/Chrome must be installed):
npm install puppeteer-core
python tools/build.py --serve      # terminal 1
node tools/browser_test.cjs        # terminal 2
```
