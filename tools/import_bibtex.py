#!/usr/bin/env python3
"""Import publications from a BibTeX file into content/publications.json.

Export BibTeX from Google Scholar (My profile → select articles → Export → BibTeX), Scopus,
ORCID, Zotero or the publisher, then run:

    python tools/import_bibtex.py my-publications.bib            # preview only
    python tools/import_bibtex.py my-publications.bib --write    # add new entries

Entries already present (same DOI or same title) are skipped, so the command is safe to re-run.
New entries get areas=[] and selected=false: review them in publications.json afterwards
(add DOI/URL if missing, choose research areas, mark selected papers).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBS_FILE = ROOT / "content" / "publications.json"

TYPE_MAP = {"article": "journal", "inproceedings": "conference", "conference": "conference",
            "incollection": "chapter", "inbook": "chapter", "book": "book"}
LATEX = {r"\&": "&", r"\%": "%", r"\_": "_", "{": "", "}": "", r"\'": "", r"\"": "", "~": " ", "--": "-"}


def clean(value: str) -> str:
    for a, b in LATEX.items():
        value = value.replace(a, b)
    return re.sub(r"\s+", " ", value).strip()


def parse_bibtex(text: str):
    entries = []
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,]+),", text):
        kind, start = m.group(1).lower(), m.end()
        depth, i = 1, start
        while i < len(text) and depth:
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        body = text[start:i - 1]
        fields = {}
        for fm in re.finditer(r"(\w+)\s*=\s*", body):
            j = fm.end()
            if j >= len(body):
                continue
            if body[j] == "{":
                d, k = 1, j + 1
                while k < len(body) and d:
                    d += {"{": 1, "}": -1}.get(body[k], 0)
                    k += 1
                val = body[j + 1:k - 1]
            elif body[j] == '"':
                k = body.index('"', j + 1)
                val = body[j + 1:k]
            else:
                val = re.match(r"[^,\n]+", body[j:]).group(0)
            fields.setdefault(fm.group(1).lower(), val)
        entries.append((kind, fields))
    return entries


def to_pub(kind, f):
    authors = []
    for a in re.split(r"\s+and\s+", f.get("author", "")):
        a = clean(a)
        if not a:
            continue
        if "," in a:
            last, first = [x.strip() for x in a.split(",", 1)]
            a = f"{first} {last}".strip()
        authors.append(a)
    venue = clean(f.get("journal") or f.get("booktitle") or f.get("publisher") or "")
    doi = clean(f.get("doi", "")).replace("https://doi.org/", "")
    return {
        "type": TYPE_MAP.get(kind, "other"),
        "title": clean(f.get("title", "")),
        "authors": authors,
        "year": int(re.sub(r"\D", "", f.get("year", "0"))[:4] or 0),
        "venue": venue,
        "volume": clean(f.get("volume", "")),
        "issue": clean(f.get("number", "")),
        "pages": clean(f.get("pages", "")),
        "publisher": clean(f.get("publisher", "")),
        "doi": doi,
        "url": clean(f.get("url", "")),
        "abstract": clean(f.get("abstract", "")),
        "abstract_source": "",
        "keywords": [k.strip() for k in clean(f.get("keywords", "")).split(",") if k.strip()],
        "areas": [],
        "selected": False,
        "pdf": "", "dataset": "", "code": "",
    }


def norm(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    data = json.loads(PUBS_FILE.read_text(encoding="utf-8"))
    have_doi = {p.get("doi", "").lower() for p in data["publications"] if p.get("doi")}
    have_title = {norm(p["title"]) for p in data["publications"]}
    excluded = {norm(t) for t in data.get("excluded_titles", [])}
    excluded_prefixes = [norm(t) for t in data.get("excluded_title_prefixes", [])]
    added = []
    for kind, fields in parse_bibtex(text):
        p = to_pub(kind, fields)
        if not p["title"] or not p["authors"] or not p["year"] or not p["venue"]:
            print(f"skip (incomplete): {p['title'] or fields}")
            continue
        t = norm(p["title"])
        if t in excluded or any(t.startswith(x) for x in excluded_prefixes) or "retracted" in t[:12]:
            print(f"skip (excluded list): {p['title'][:90]}")
            continue
        if (p["doi"] and p["doi"].lower() in have_doi) or norm(p["title"]) in have_title:
            print(f"skip (already listed): {p['title']}")
            continue
        have_title.add(norm(p["title"]))
        added.append(p)
        print(f"NEW  {p['year']}  {p['title']}  —  {p['venue']}")
    if "--write" in sys.argv and added:
        data["publications"].extend(added)
        PUBS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Added {len(added)} publication(s) to {PUBS_FILE.relative_to(ROOT)}. Review them, then run tools/build.py.")
    elif added:
        print(f"{len(added)} new publication(s). Re-run with --write to add them.")


if __name__ == "__main__":
    main()
