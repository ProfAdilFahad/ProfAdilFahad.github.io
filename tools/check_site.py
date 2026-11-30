#!/usr/bin/env python3
"""Pre-publication checks for the generated site in _site/ (standard library only).

    python tools/check_site.py              # internal checks
    python tools/check_site.py --external   # also verify every external link responds

Checks: every page has <title>, meta description, one <h1>, lang/dir, canonical + hreflang pairs
(indexable pages), Open Graph, valid JSON-LD; every internal link/asset resolves; sitemap URLs exist
and match canonicals; robots.txt points to the sitemap; Google Scholar citation_* tags on paper pages;
no duplicate titles/descriptions; no http:// resources.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.html_attrs, self.metas, self.links, self.hrefs, self.srcs = {}, [], [], [], []
        self.h1 = 0
        self.title = ""
        self._in_title = False
        self._in_ld = False
        self.ld_blocks, self._ld = [], ""
        self.imgs_no_alt = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.html_attrs = a
        elif tag == "meta":
            self.metas.append(a)
        elif tag == "link":
            self.links.append(a)
            if a.get("href"):
                self.srcs.append(a["href"])
        elif tag == "a" and a.get("href"):
            self.hrefs.append(a["href"])
        elif tag in ("img", "script", "source") and (a.get("src") or a.get("srcset")):
            self.srcs.append(a.get("src") or a.get("srcset").split()[0])
            if tag == "img" and a.get("alt") is None:
                self.imgs_no_alt += 1
        if tag == "h1":
            self.h1 += 1
        if tag == "title":
            self._in_title = True
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in_ld, self._ld = True, ""

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._in_ld:
            self.ld_blocks.append(self._ld)
            self._in_ld = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_ld:
            self._ld += data

    def meta(self, key, attr="name"):
        return [m.get("content", "") for m in self.metas if m.get(attr) == key]


def main():
    if not OUT.exists():
        sys.exit("Run python tools/build.py first.")
    errors, warnings = [], []
    sitemap = (OUT / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    if not locs:
        errors.append("sitemap.xml has no URLs")
    origin = "{0.scheme}://{0.netloc}".format(urlparse(locs[0])) if locs else ""
    robots = (OUT / "robots.txt").read_text(encoding="utf-8")
    if "Sitemap:" not in robots or "Disallow: /\n" in robots:
        errors.append("robots.txt must allow crawling and reference the sitemap")

    verification = {f.name for f in (ROOT / "content" / "verification").glob("*")} if (ROOT / "content" / "verification").is_dir() else set()
    html_files = sorted(f for f in OUT.rglob("*.html") if not (f.parent == OUT and f.name in verification))
    titles, descs, externals = {}, {}, set()
    canon_set = set()
    for f in html_files:
        rel = "/" + f.relative_to(OUT).as_posix()
        page_url = rel[:-len("index.html")] if rel.endswith("index.html") else rel
        p = Page()
        p.feed(f.read_text(encoding="utf-8"))
        tag = page_url
        noindex = any("noindex" in c for c in p.meta("robots"))
        if not p.title.strip():
            errors.append(f"{tag}: missing <title>")
        d = p.meta("description")
        if not d or len(d[0]) < 50:
            errors.append(f"{tag}: missing/short meta description")
        elif len(d[0]) > 170:
            warnings.append(f"{tag}: meta description {len(d[0])} chars (Google shows ~155-160)")
        if p.h1 != 1:
            errors.append(f"{tag}: {p.h1} <h1> elements")
        if p.imgs_no_alt:
            errors.append(f"{tag}: {p.imgs_no_alt} image(s) without alt")
        lang, d_ = p.html_attrs.get("lang"), p.html_attrs.get("dir")
        exp_lang = "ar" if page_url.startswith("/ar/") else "en"
        if f.name != "404.html" and (lang != exp_lang or d_ != ("rtl" if exp_lang == "ar" else "ltr")):
            errors.append(f"{tag}: html lang/dir = {lang}/{d_}")
        for block in p.ld_blocks:
            try:
                data = json.loads(block)
                if "@context" not in data or "@type" not in data:
                    errors.append(f"{tag}: JSON-LD without @context/@type")
            except json.JSONDecodeError as ex:
                errors.append(f"{tag}: invalid JSON-LD ({ex})")
        for k in ("og:title", "og:description", "og:image", "og:url"):
            if not p.meta(k, "property"):
                errors.append(f"{tag}: missing {k}")
        if not noindex:
            canon = [l["href"] for l in p.links if l.get("rel") == "canonical"]
            if len(canon) != 1:
                errors.append(f"{tag}: needs exactly one canonical")
            else:
                canon_set.add(canon[0])
                if urlparse(canon[0]).path != page_url:
                    errors.append(f"{tag}: canonical {canon[0]} does not match the page")
            hl = {l.get("hreflang"): l["href"] for l in p.links if l.get("rel") == "alternate" and l.get("hreflang")}
            if set(hl) != {"en", "ar", "x-default"}:
                errors.append(f"{tag}: hreflang set {sorted(hl)}")
            for h in hl.values():
                target = OUT / urlparse(h).path.lstrip("/")
                if not (target / "index.html").exists():
                    errors.append(f"{tag}: hreflang target missing {h}")
            titles.setdefault(p.title, []).append(tag)
            if d:
                descs.setdefault(d[0], []).append(tag)
            if not any(x.endswith("schema.org") or '"@context"' in x for x in p.ld_blocks):
                warnings.append(f"{tag}: no structured data")
        # Scholar tags on English paper pages
        if re.match(r"^/publications/[^/]+/$", page_url):
            for k in ("citation_title", "citation_author", "citation_publication_date"):
                if not p.meta(k):
                    errors.append(f"{tag}: missing {k}")
            if not (p.meta("citation_journal_title") or p.meta("citation_conference_title") or p.meta("citation_inbook_title")):
                errors.append(f"{tag}: missing citation_journal_title/conference_title")
        # links and resources
        for link in p.hrefs + p.srcs:
            if link.startswith(("mailto:", "tel:", "#", "data:")):
                continue
            if link.startswith("http://") and "localhost" not in link:
                errors.append(f"{tag}: insecure http:// link {link}")
            absu = urljoin(origin + page_url, link)
            u = urlparse(absu)
            if origin and f"{u.scheme}://{u.netloc}" == origin:
                target = OUT / u.path.lstrip("/")
                if u.path.endswith("/"):
                    target = target / "index.html"
                if not target.exists():
                    errors.append(f"{tag}: broken internal link {link}")
            elif u.scheme in ("http", "https"):
                externals.add(absu.split("#")[0])
    for loc in locs:
        path = urlparse(loc).path
        if not (OUT / path.lstrip("/") / "index.html").exists():
            errors.append(f"sitemap URL has no page: {loc}")
        if loc not in canon_set:
            errors.append(f"sitemap URL is not a canonical URL: {loc}")
    for t, pages in titles.items():
        if len(pages) > 1:
            errors.append(f"duplicate <title> on {pages}")
    for d, pages in descs.items():
        if len(pages) > 1:
            warnings.append(f"duplicate description on {pages}")

    if "--external" in sys.argv:
        for link in sorted(externals):
            if "localhost" in link:
                continue
            if "scholar.google." in link:  # Google Scholar forbids automated requests: verify by hand
                print(f"  skip {link} (verify manually in a browser)")
                continue
            status = check_external(link)
            if status is None or status >= 400:
                (warnings if status in (401, 403, 405, 429, 999) else errors).append(f"external link {link} -> {status}")
            print(f"  {status}  {link}")

    print(f"Checked {len(html_files)} HTML files, {len(locs)} sitemap URLs, {len(externals)} external links.")
    for w in warnings:
        print("WARNING:", w)
    for e_ in errors:
        print("ERROR:", e_)
    print("OK — no errors." if not errors else f"{len(errors)} error(s).")
    sys.exit(1 if errors else 0)


def check_external(link):
    headers = {"User-Agent": "Mozilla/5.0 (compatible; site-link-check/1.0)"}
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(link, method=method, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status
        except urllib.error.HTTPError as ex:
            if method == "HEAD" and ex.code in (403, 404, 405, 429):
                continue
            return ex.code
        except Exception:
            if method == "GET":
                return None
    return None


if __name__ == "__main__":
    main()
