#!/usr/bin/env python3
"""Static site generator for the bilingual academic website (V6).

Reads   content/*.json  (+ content/datasets/*.json)
Writes  _site/          (plain HTML/CSS/JS ready for GitHub Pages)

Usage:
    python tools/build.py                 # build into _site/
    python tools/build.py --serve         # build, then preview at http://localhost:8000
    SITE_URL=https://name.github.io python tools/build.py   # override base_url

Only the Python standard library is used.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
OUT = ROOT / "_site"
LANGS = ("en", "ar")


# --------------------------------------------------------------------------- helpers
def e(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def load(name):
    with open(CONTENT / name, encoding="utf-8") as fh:
        return json.load(fh)


def tr(value, lang):
    """Return the text for a language from {"en":..,"ar":..} or a plain string."""
    if isinstance(value, dict):
        return value.get(lang) or value.get("en") or ""
    return value or ""


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


SITE = load("site.json")
PROFILE = load("profile.json")
PUBS = load("publications.json")["publications"]
PROJECTS = load("projects.json")["projects"]
REPOS = load("code.json")["repositories"]
NEWS = load("news.json")["news"]
DATASETS = []
for f in sorted((CONTENT / "datasets").glob("*.json")):
    if f.name.startswith("_"):
        continue
    with open(f, encoding="utf-8") as fh:
        DATASETS.append(json.load(fh))

BASE_URL = (os.environ.get("SITE_URL") or SITE["base_url"]).rstrip("/")
_parsed = urlparse(BASE_URL)
ORIGIN = f"{_parsed.scheme}://{_parsed.netloc}"
PREFIX = _parsed.path.rstrip("/")  # "" for a user site, "/repo" for a project site
if "USERNAME" in BASE_URL:
    print("WARNING: base_url still contains USERNAME - set it in content/site.json "
          "(GitHub Actions sets SITE_URL automatically).", file=sys.stderr)


def git_datetime() -> str:
    """Last commit time as strict ISO 8601 with timezone, e.g. 2026-12-01T18:42:13+03:00."""
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cI"], cwd=ROOT,
                             capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except Exception:
        pass
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


# Schema.org dateModified must be a full datetime (Google rejects a bare date);
# the sitemap <lastmod> keeps the plain YYYY-MM-DD form.
LASTMOD_ISO = git_datetime()
LASTMOD = LASTMOD_ISO[:10]
YEAR = dt.date.today().year


def file_hash(rel):
    p = ROOT / rel
    return hashlib.sha1(p.read_bytes()).hexdigest()[:10] if p.exists() else "0"


CSS_V = file_hash("assets/css/style.css")
JS_V = file_hash("assets/js/main.js")


def url(lang: str, path: str = "") -> str:
    """Site-relative URL of a page (path like 'publications/' or '')."""
    return f"{PREFIX}/" + ("ar/" if lang == "ar" else "") + path


def abs_url(lang: str, path: str = "") -> str:
    return ORIGIN + url(lang, path)


def asset(path: str) -> str:
    return f"{PREFIX}/{path}"


def abs_asset(path: str) -> str:
    return ORIGIN + asset(path)


def exists(rel: str) -> bool:
    return bool(rel) and (ROOT / rel).is_file()


# --------------------------------------------------------------------------- UI text
T = {
    "skip": {"en": "Skip to main content", "ar": "انتقل إلى المحتوى الرئيسي"},
    "uni_site": {"en": "University Website", "ar": "موقع الجامعة"},
    "menu": {"en": "Menu", "ar": "القائمة"},
    "close": {"en": "Close", "ar": "إغلاق"},
    "main_nav": {"en": "Main navigation", "ar": "التنقل الرئيسي"},
    "section_nav": {"en": "Academic profile sections", "ar": "أقسام الملف الأكاديمي"},
    "academic_profile": {"en": "Academic Profile", "ar": "الملف الأكاديمي"},
    "breadcrumbs": {"en": "Breadcrumb", "ar": "مسار التنقل"},
    "switch_to": {"en": "العربية", "ar": "English"},
    "switch_label": {"en": "Read this page in Arabic", "ar": "Read this page in English"},
    "footer_line": {"en": "Personal Academic Website · Al-Baha University", "ar": "الموقع الأكاديمي الشخصي · جامعة الباحة"},
    "footer_disclaimer": {"en": "Personal research and academic profile — not an official university website.",
                          "ar": "موقع بحثي وأكاديمي شخصي — ليس الموقع الرسمي للجامعة."},
    "research_impact": {"en": "Research Impact", "ar": "الأثر البحثي"},
    "research_interests": {"en": "Research Interests", "ar": "الاهتمامات البحثية"},
    "selected_pubs": {"en": "Selected Publications", "ar": "أبحاث مختارة"},
    "all_pubs": {"en": "View all publications", "ar": "عرض جميع الأبحاث"},
    "news": {"en": "News & Achievements", "ar": "الأخبار والإنجازات"},
    "explore": {"en": "Explore", "ar": "استكشف"},
    "email": {"en": "Email", "ar": "البريد الجامعي"},
    "mobile": {"en": "Mobile", "ar": "الجوال"},
    "university_email": {"en": "University email", "ar": "البريد الجامعي"},
    "academic_profiles": {"en": "Academic Profiles", "ar": "الحسابات العلمية"},
    "journal": {"en": "Journal article", "ar": "بحث في مجلة"},
    "conference": {"en": "Conference paper", "ar": "بحث في مؤتمر"},
    "chapter": {"en": "Book chapter", "ar": "فصل في كتاب"},
    "book": {"en": "Book", "ar": "كتاب"},
    "other": {"en": "Other", "ar": "أخرى"},
    "journal_pl": {"en": "Journal Articles", "ar": "أبحاث المجلات"},
    "conference_pl": {"en": "Conference Papers", "ar": "أبحاث المؤتمرات"},
    "details": {"en": "Details", "ar": "التفاصيل"},
    "doi": {"en": "DOI", "ar": "DOI"},
    "publisher_page": {"en": "Publisher", "ar": "صفحة الناشر"},
    "bibtex": {"en": "BibTeX", "ar": "BibTeX"},
    "copy_citation": {"en": "Copy citation", "ar": "نسخ الاستشهاد"},
    "copy_bibtex": {"en": "Copy BibTeX", "ar": "نسخ BibTeX"},
    "download_bibtex": {"en": "Download BibTeX", "ar": "تحميل BibTeX"},
    "copied": {"en": "Copied ✓", "ar": "تم النسخ ✓"},
    "pdf": {"en": "PDF", "ar": "PDF"},
    "dataset": {"en": "Dataset", "ar": "البيانات"},
    "code": {"en": "Code", "ar": "الكود"},
    "citations_label": {"en": "citations", "ar": "استشهادًا"},
    "search_title": {"en": "Search by title", "ar": "البحث بعنوان البحث"},
    "search_venue": {"en": "Search by journal / conference", "ar": "البحث باسم المجلة أو المؤتمر"},
    "area": {"en": "Research area", "ar": "المجال البحثي"},
    "all_areas": {"en": "All areas", "ar": "جميع المجالات"},
    "type": {"en": "Publication type", "ar": "نوع المنشور"},
    "all_types": {"en": "All types", "ar": "جميع الأنواع"},
    "sort": {"en": "Sort by", "ar": "الترتيب"},
    "newest": {"en": "Year (newest first)", "ar": "السنة (الأحدث أولًا)"},
    "oldest": {"en": "Year (oldest first)", "ar": "السنة (الأقدم أولًا)"},
    "most_cited": {"en": "Most cited", "ar": "الأكثر استشهادًا"},
    "by_title": {"en": "Title (A–Z)", "ar": "العنوان (أ–ي)"},
    "showing": {"en": "Showing {n} of {total} publications", "ar": "عرض {n} من أصل {total} بحثًا"},
    "no_match": {"en": "No publications match these filters.", "ar": "لا توجد أبحاث مطابقة لمعايير البحث."},
    "full_list": {"en": "Publication List", "ar": "قائمة الأبحاث"},
    "authors": {"en": "Authors", "ar": "المؤلفون"},
    "year": {"en": "Year", "ar": "سنة النشر"},
    "venue_journal": {"en": "Journal", "ar": "المجلة"},
    "venue_conf": {"en": "Conference", "ar": "المؤتمر"},
    "venue_other": {"en": "Published in", "ar": "مكان النشر"},
    "volume": {"en": "Volume", "ar": "المجلد"},
    "issue": {"en": "Issue", "ar": "العدد"},
    "pages": {"en": "Pages", "ar": "الصفحات"},
    "article_number": {"en": "Article number", "ar": "رقم البحث"},
    "publisher": {"en": "Publisher", "ar": "الناشر"},
    "abstract": {"en": "Abstract", "ar": "الملخص"},
    "abstract_missing": {"en": "The abstract is available on the publisher’s page:", "ar": "الملخص متاح في صفحة الناشر:"},
    "keywords": {"en": "Keywords", "ar": "الكلمات المفتاحية"},
    "areas": {"en": "Research areas", "ar": "المجالات البحثية"},
    "links": {"en": "Links", "ar": "الروابط"},
    "cite": {"en": "How to cite", "ar": "طريقة الاستشهاد"},
    "back_pubs": {"en": "Back to publications", "ar": "العودة إلى الأبحاث المنشورة"},
    "related_pubs": {"en": "Related publications", "ar": "أبحاث مرتبطة"},
    "pub_lang_note": {"en": "", "ar": "تُعرض البيانات الببليوغرافية بلغة النشر الأصلية (الإنجليزية)."},
    "citation_note": {"en": "Citation counts are a Google Scholar snapshot", "ar": "أعداد الاستشهادات لقطة من Google Scholar"},
    "coming": {"en": "Verified {what} will be published here as they become available.",
               "ar": "ستُنشر هنا {what} الموثقة فور توفرها."},
    "meanwhile": {"en": "Meanwhile, see:", "ar": "يمكنكم في الأثناء الاطلاع على:"},
    "download_cv": {"en": "Download CV (PDF)", "ar": "تحميل السيرة الذاتية (PDF)"},
    "education": {"en": "Education", "ar": "المؤهلات العلمية"},
    "appointments": {"en": "Academic Appointments", "ar": "التدرج الأكاديمي"},
    "leadership": {"en": "Academic Leadership at Al-Baha University", "ar": "الخبرات القيادية بجامعة الباحة"},
    "memberships": {"en": "Professional Memberships", "ar": "العضويات المهنية"},
    "editorial": {"en": "Editorial and Peer-Review Service", "ar": "التحرير والتحكيم العلمي"},
    "recognition": {"en": "Awards and Recognition", "ar": "الجوائز والتكريم"},
    "memberships_service": {"en": "Memberships and Academic Service", "ar": "العضويات والأنشطة العلمية"},
    "research_innovation": {"en": "Research and Innovation", "ar": "البحث والابتكار"},
    "related_pubs_area": {"en": "Publications in this area", "ar": "الأبحاث في هذا المجال"},
    "courses": {"en": "Courses", "ar": "المقررات الدراسية"},
    "theses": {"en": "Supervised Theses", "ar": "الرسائل العلمية"},
    "location": {"en": "Location", "ar": "الموقع"},
    "dataset_sections": {"en": "On this page", "ar": "محتويات الصفحة"},
    "version": {"en": "Version", "ar": "الإصدار"},
    "license": {"en": "License", "ar": "الترخيص"},
    "published": {"en": "Published", "ar": "تاريخ النشر"},
    "repository": {"en": "Repository", "ar": "المستودع"},
    "language": {"en": "Language", "ar": "لغة البرمجة"},
    "view_dataset": {"en": "View dataset", "ar": "عرض مجموعة البيانات"},
    "not_found_title": {"en": "Page not found", "ar": "الصفحة غير موجودة"},
}

DATASET_PARTS = [
    ("overview", {"en": "Dataset Overview", "ar": "نظرة عامة"}),
    ("motivation", {"en": "Research Motivation", "ar": "الدافع البحثي"}),
    ("contributions", {"en": "Main Contributions", "ar": "الإسهامات الرئيسة"}),
    ("methodology", {"en": "Data Collection Methodology", "ar": "منهجية جمع البيانات"}),
    ("architecture", {"en": "Dataset Architecture", "ar": "بنية مجموعة البيانات"}),
    ("distribution", {"en": "Dataset Distribution", "ar": "توزيع البيانات"}),
    ("features", {"en": "Feature Description", "ar": "وصف الخصائص"}),
    ("statistics", {"en": "Descriptive Statistics", "ar": "الإحصاءات الوصفية"}),
    ("benchmarks", {"en": "Benchmark Results", "ar": "نتائج المقارنة المرجعية"}),
    ("downloads", {"en": "Download Links", "ar": "روابط التحميل"}),
    ("source_code", {"en": "Source Code", "ar": "الكود المصدري"}),
    ("citation", {"en": "Citation", "ar": "الاستشهاد"}),
    ("license", {"en": "License", "ar": "الترخيص"}),
    ("version_history", {"en": "Version History", "ar": "سجل الإصدارات"}),
]


def t(key, lang):
    return T[key][lang]


# --------------------------------------------------------------------------- sections
SECTIONS = [
    {"key": "home", "path": "", "label": {"en": "Home", "ar": "الرئيسية"}},
    {"key": "about", "path": "about/", "label": {"en": "Biography", "ar": "النبذة الأكاديمية"}, "top": {"en": "About", "ar": "نبذة عني"}},
    {"key": "education", "path": "education/", "label": {"en": "Education", "ar": "المؤهلات العلمية"}},
    {"key": "research", "path": "research/", "label": {"en": "Research Interests", "ar": "الاهتمامات البحثية"}, "top": {"en": "Research", "ar": "البحث العلمي"}},
    {"key": "publications", "path": "publications/", "label": {"en": "Publications", "ar": "الأبحاث المنشورة"}, "top": {"en": "Publications", "ar": "الأبحاث المنشورة"}},
    {"key": "projects", "path": "projects/", "label": {"en": "Research Projects", "ar": "المشروعات البحثية"}},
    {"key": "datasets", "path": "datasets/", "label": {"en": "Datasets", "ar": "مجموعات البيانات"}, "top": {"en": "Datasets", "ar": "مجموعات البيانات"}},
    {"key": "code", "path": "code/", "label": {"en": "Source Code", "ar": "الأكواد البرمجية"}},
    {"key": "teaching", "path": "teaching/", "label": {"en": "Teaching", "ar": "التدريس"}},
    {"key": "supervision", "path": "supervision/", "label": {"en": "Research Supervision", "ar": "الإشراف العلمي"}},
    {"key": "activities", "path": "activities/", "label": {"en": "Academic Activities", "ar": "الأنشطة الأكاديمية"}},
    {"key": "cv", "path": "cv/", "label": {"en": "Curriculum Vitae", "ar": "السيرة الذاتية"}, "top": {"en": "CV", "ar": "السيرة الذاتية"}},
    {"key": "contact", "path": "contact/", "label": {"en": "Contact", "ar": "التواصل"}, "top": {"en": "Contact", "ar": "التواصل"}},
]
SEC = {s["key"]: s for s in SECTIONS}

NAME = SITE["name"]
HNAME = SITE["honorific_name"]
INTERESTS = PROFILE["research_interests"]
AREA = {a["id"]: a for a in INTERESTS}
PROFILES = [p for p in SITE["profiles"] if p.get("url")]
PERSON_ID = ORIGIN + PREFIX + "/#person"
WEBSITE_ID = ORIGIN + PREFIX + "/#website"
PHOTO = SITE["photo"]
LOGO = SITE["logo"]

DESCRIPTIONS = {
    "home": {"en": "Prof. Adil Fahad Alorabi, Professor of Computer Science at Al-Baha University, Saudi Arabia: research in cybersecurity, AI, machine learning, IoT and SCADA security.",
             "ar": "الأستاذ الدكتور عادل بن فهد العرابي الحارثي، أستاذ علوم الحاسب بجامعة الباحة: أبحاث في الأمن السيبراني والذكاء الاصطناعي وتعلم الآلة وإنترنت الأشياء وأمن أنظمة SCADA."},
    "about": {"en": "Biography of Prof. Adil Fahad Alorabi, Professor of Computer Science at Al-Baha University: academic career, research focus, leadership roles and professional service.",
              "ar": "النبذة الأكاديمية للأستاذ الدكتور عادل بن فهد العرابي الحارثي، أستاذ علوم الحاسب بجامعة الباحة: المسيرة الأكاديمية والتوجهات البحثية والمناصب القيادية والخدمة العلمية."},
    "education": {"en": "Education of Prof. Adil Fahad Alorabi: PhD in Computer Science and Master of IT from RMIT University, Australia; BSc from King Abdulaziz University.",
                  "ar": "المؤهلات العلمية للأستاذ الدكتور عادل بن فهد العرابي الحارثي: الدكتوراه والماجستير من جامعة RMIT بأستراليا، والبكالوريوس من جامعة الملك عبدالعزيز."},
    "research": {"en": "Research interests of Prof. Adil Fahad Alorabi: AI and machine learning, cybersecurity and SCADA/ICS security, IoT, data science and cloud security.",
                 "ar": "الاهتمامات البحثية للأستاذ الدكتور عادل بن فهد العرابي الحارثي: الذكاء الاصطناعي، والأمن السيبراني وأنظمة التحكم الصناعية، وإنترنت الأشياء، وعلم البيانات."},
    "publications": {"en": "Publications of Prof. Adil Fahad Alorabi (Adil Fahad) in IEEE, Elsevier and Wiley journals on SCADA security, big-data clustering and deep learning, with DOI and BibTeX.",
                     "ar": "الأبحاث المحكمة للأستاذ الدكتور عادل بن فهد العرابي الحارثي في مجلات IEEE وElsevier وWiley: أمن أنظمة SCADA وعنقدة البيانات الضخمة والتعلم العميق، مع DOI وBibTeX."},
    "projects": {"en": "Research projects led or contributed to by Prof. Adil Fahad Alorabi at Al-Baha University.",
                 "ar": "المشروعات البحثية للأستاذ الدكتور عادل بن فهد العرابي الحارثي في جامعة الباحة."},
    "datasets": {"en": "Research datasets by Prof. Adil Fahad Alorabi for cybersecurity, intrusion detection and AI research, with documentation, benchmarks and downloads.",
                 "ar": "مجموعات البيانات البحثية التي نشرها الأستاذ الدكتور عادل بن فهد العرابي الحارثي في الأمن السيبراني والذكاء الاصطناعي، مع التوثيق وروابط التحميل."},
    "code": {"en": "Source code and algorithms accompanying the research of Prof. Adil Fahad Alorabi.",
             "ar": "الأكواد البرمجية والخوارزميات المصاحبة لأبحاث الأستاذ الدكتور عادل بن فهد العرابي الحارثي."},
    "teaching": {"en": "Teaching by Prof. Adil Fahad Alorabi at Al-Baha University: Network Security, Distributed Systems and Research Methods.",
                 "ar": "المقررات التي يدرّسها الأستاذ الدكتور عادل بن فهد العرابي الحارثي في جامعة الباحة: أمن الشبكات والأنظمة الموزعة ومناهج البحث."},
    "supervision": {"en": "Postgraduate research supervision by Prof. Adil Fahad Alorabi: master’s theses and PhD examination in AI, cybersecurity, IoT, data science and cloud security.",
                    "ar": "الإشراف العلمي للأستاذ الدكتور عادل بن فهد العرابي الحارثي على رسائل الماجستير ومناقشة أطروحات الدكتوراه في الذكاء الاصطناعي والأمن السيبراني."},
    "activities": {"en": "Academic activities of Prof. Adil Fahad Alorabi: leadership roles at Al-Baha University, IEEE membership, editorial board service, peer review and recognition.",
                   "ar": "الأنشطة الأكاديمية للأستاذ الدكتور عادل بن فهد العرابي الحارثي: المناصب القيادية في جامعة الباحة وعضوية IEEE وهيئة التحرير والتحكيم العلمي والتكريم."},
    "cv": {"en": "Academic curriculum vitae of Prof. Adil Fahad Alorabi: education, academic appointments, leadership, memberships and publications.",
           "ar": "السيرة الذاتية الأكاديمية للأستاذ الدكتور عادل بن فهد العرابي الحارثي: المؤهلات والتدرج الأكاديمي والخبرات القيادية والعضويات والأبحاث."},
    "contact": {"en": "Contact Prof. Adil Fahad Alorabi, Professor of Computer Science, Al-Baha University, Saudi Arabia — university email and academic profiles.",
                "ar": "معلومات التواصل مع الأستاذ الدكتور عادل بن فهد العرابي الحارثي، أستاذ علوم الحاسب بجامعة الباحة — البريد الجامعي والحسابات العلمية."},
}


# --------------------------------------------------------------------------- publication helpers
def split_name(full: str):
    if "," in full:
        family, given = [x.strip() for x in full.split(",", 1)]
    else:
        parts = full.split()
        family, given = parts[-1], " ".join(parts[:-1])
    return given, family


def initials(given: str) -> str:
    out = []
    for part in re.split(r"\s+", given.strip()):
        if not part:
            continue
        out.append("-".join(p[0] + "." for p in part.split("-") if p))
    return " ".join(out)


ALIASES = {a.lower() for a in SITE.get("publication_name_aliases", [])} | {SITE["name"]["en"].lower()}


def is_me(name: str) -> bool:
    return name.lower() in ALIASES


def pages_display(p):
    return (p.get("pages") or "").replace("--", "–").replace("-", "–")


def page_range(p):
    pg = (p.get("pages") or "").replace("–", "-").replace("--", "-")
    if "-" in pg:
        a, b = pg.split("-", 1)
        return a.strip(), b.strip()
    return (pg.strip(), "") if pg else ("", "")


def apa_citation(p) -> str:
    names = []
    for a in p["authors"]:
        g, f = split_name(a)
        names.append(f"{f}, {initials(g)}" if g else f)
    if len(names) == 1:
        auth = names[0]
    elif len(names) <= 20:
        auth = ", ".join(names[:-1]) + ", & " + names[-1]
    else:
        auth = ", ".join(names[:19]) + ", … " + names[-1]
    s = f"{auth} ({p['year']}). {p['title']}. {p['venue']}"
    if p.get("volume"):
        s += f", {p['volume']}"
        if p.get("issue"):
            s += f"({p['issue']})"
    if p.get("pages"):
        s += f", {pages_display(p)}"
    elif p.get("article_number"):
        s += f", Article {p['article_number']}"
    s += "."
    if p.get("doi"):
        s += f" https://doi.org/{p['doi']}"
    return s


def bib_escape(s: str) -> str:
    return s.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")


def bibtex(p) -> str:
    if p.get("bibtex"):
        return p["bibtex"].strip()
    first_family = slugify(split_name(p["authors"][0])[1]).replace("-", "") or "paper"
    stop = {"a", "an", "the", "on", "of", "for", "toward", "towards", "and", "in", "to"}
    word = next((w for w in re.findall(r"[A-Za-z]+", p["title"]) if w.lower() not in stop), "paper").lower()
    key = p.get("bibkey") or f"{first_family}{p['year']}{word}"
    kind = {"journal": "article", "conference": "inproceedings", "chapter": "incollection", "book": "book"}.get(p["type"], "misc")
    fields = [("title", "{" + bib_escape(p["title"]) + "}"),
              ("author", " and ".join(f"{split_name(a)[1]}, {split_name(a)[0]}" for a in p["authors"]))]
    venue_field = {"article": "journal", "inproceedings": "booktitle", "incollection": "booktitle"}.get(kind, "howpublished")
    fields.append((venue_field, bib_escape(p["venue"])))
    for k in ("volume", "issue", "pages", "article_number", "publisher"):
        if p.get(k):
            name = {"issue": "number", "article_number": "eid"}.get(k, k)
            val = p[k].replace("-", "--") if k == "pages" else p[k]
            fields.append((name, bib_escape(str(val))))
    fields.append(("year", str(p["year"])))
    if p.get("doi"):
        fields.append(("doi", p["doi"]))
    if p.get("url"):
        fields.append(("url", p["url"]))
    body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields)
    return f"@{kind}{{{key},\n{body}\n}}"


def pub_date_iso(p):
    return str(p.get("date") or p["year"])


def pub_date_slash(p):
    return pub_date_iso(p).replace("-", "/")


def pub_slug(p):
    return p.get("slug") or f"{slugify(' '.join(p['title'].split()[:8]))}-{p['year']}"


def pub_path(p):
    return f"publications/{pub_slug(p)}/"


def pub_pdf(p):
    return p.get("pdf") if exists(p.get("pdf", "")) else ""


def authors_html(p):
    parts = []
    for a in p["authors"]:
        parts.append(f'<span class="me">{e(a)}</span>' if is_me(a) else e(a))
    return ", ".join(parts)


def venue_html(p):
    s = f"<em>{e(p['venue'])}</em>"
    if p.get("volume"):
        s += f", {e(p['volume'])}"
        if p.get("issue"):
            s += f"({e(p['issue'])})"
    if p.get("pages"):
        s += f", {e(pages_display(p))}"
    elif p.get("article_number"):
        s += f", Article {e(p['article_number'])}"
    return s + f" · {e(p['year'])}"


def dataset_by_slug(slug):
    return next((d for d in DATASETS if d.get("slug") == slug), None)


def link_or_internal(value, lang):
    """Dataset/code fields may be an external URL or a dataset slug."""
    if not value:
        return ""
    if value.startswith("http"):
        return value
    d = dataset_by_slug(value)
    return url(lang, f"datasets/{value}/") if d else ""


def pub_actions(p, lang, detail=True):
    items = []
    if detail:
        items.append(f'<a href="{e(url(lang, pub_path(p)))}">{e(t("details", lang))}</a>')
    if p.get("doi"):
        items.append(f'<a href="https://doi.org/{e(p["doi"])}" rel="noopener">{e(t("doi", lang))}</a>')
    if p.get("url"):
        items.append(f'<a href="{e(p["url"])}" rel="noopener">{e(t("publisher_page", lang))}</a>')
    if pub_pdf(p):
        items.append(f'<a href="{e(asset(p["pdf"]))}">{e(t("pdf", lang))}</a>')
    items.append(f'<a href="{e(url("en", pub_path(p)) + "citation.bib")}" download="{e(pub_slug(p))}.bib">{e(t("bibtex", lang))}</a>')
    items.append(f'<button type="button" class="js-only" data-copy="{e(apa_citation(p))}" data-copied="{e(t("copied", lang))}">{e(t("copy_citation", lang))}</button>')
    ds = link_or_internal(p.get("dataset"), lang)
    if ds:
        items.append(f'<a href="{e(ds)}">{e(t("dataset", lang))}</a>')
    if p.get("code"):
        items.append(f'<a href="{e(p["code"])}" rel="noopener">{e(t("code", lang))}</a>')
    return '<div class="pub-actions">' + "".join(items) + "</div>"


def pub_item(p, lang, heading="h3", with_data=False):
    data = ""
    if with_data:
        data = (f' data-title="{e(p["title"])}" data-venue="{e(p["venue"])}" data-type="{e(p["type"])}"'
                f' data-areas="{e(" ".join(p.get("areas", [])))}" data-date="{e(pub_date_iso(p))}"'
                f' data-citations="{e((p.get("citations") or {}).get("count", 0))}"')
    cites = p.get("citations") or {}
    meta = [f'<span class="badge">{e(t(p["type"] if p["type"] in T else "other", lang))}</span>']
    if cites.get("count"):
        meta.append(f'<span>{e(f"{cites["count"]:,}")} citations ({e(cites.get("as_of", ""))})</span>')
    return (f'<li class="publication" lang="en" dir="ltr"{data}>'
            f'<{heading}><a href="{e(url(lang, pub_path(p)))}">{e(p["title"])}</a></{heading}>'
            f'<p class="pub-authors">{authors_html(p)}</p>'
            f'<p class="pub-venue">{venue_html(p)}</p>'
            f'<p class="pub-meta">{" ".join(meta)}</p>'
            f'{pub_actions(p, lang, detail=True)}</li>')


def sorted_pubs():
    return sorted(PUBS, key=lambda p: pub_date_iso(p), reverse=True)


# --------------------------------------------------------------------------- shared markup
def picture(base, alt, width, height, cls="", eager=False, ext=None):
    ext = ext or ("png" if base.endswith("logo") else "jpg")
    loading = 'fetchpriority="high"' if eager else 'loading="lazy"'
    webp = f'<source type="image/webp" srcset="{e(asset(base + ".webp"))}">' if exists(base + ".webp") else ""
    return (f'<picture>{webp}<img src="{e(asset(base + "." + ext))}" alt="{e(alt)}" width="{width}" height="{height}"'
            f' class="{cls}" {loading} decoding="async"></picture>')


def profile_links(lang, include_email=True):
    items = [f'<li><a href="{e(p["url"])}" rel="me noopener">{e(tr(p["label"], lang))}</a></li>' for p in PROFILES]
    if include_email:
        items.append(f'<li><a href="mailto:{e(SITE["email"])}">{e(t("email", lang))}</a></li>')
    return '<ul class="profile-links">' + "".join(items) + "</ul>"


def metrics_html(lang):
    m = SITE.get("metrics")
    if not m:
        return ""
    lis = "".join(f'<li><strong>{e(i["value"])}</strong><span>{e(tr(i["label"], lang))}</span></li>' for i in m["items"])
    return f'<ul class="metrics">{lis}</ul><p class="notice">{e(tr(m["note"], lang))}</p>'


def section_has_content(key):
    return {"projects": bool(PROJECTS), "datasets": bool(DATASETS), "code": bool(REPOS)}.get(key, True)


def nav_links(lang, active, cls_top=False):
    out = []
    for s in SECTIONS:
        if cls_top and "top" not in s:
            continue
        cur = ' aria-current="page"' if s["key"] == active else ""
        label = tr(s.get("top"), lang) if cls_top else tr(s["label"], lang)
        out.append((s, cur, label))
    return out


HOME_ICON = ('<svg aria-hidden="true" focusable="false" fill="currentColor" width="26" height="26" viewBox="0 0 24 24">'
             '<path d="M2 11 12 2l10 9-2 2-2-2v10h-5v-6h-3v6H6V11l-2 2z"/></svg>')
MENU_ICON = ('<svg aria-hidden="true" focusable="false" fill="currentColor" width="22" height="22" viewBox="0 0 24 24">'
             '<path d="M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z"/></svg>')


def header_html(lang, path):
    other = "ar" if lang == "en" else "en"
    chevron = "›"  # mirrored automatically in RTL
    return f"""<a class="skip-link" href="#main">{e(t("skip", lang))}</a>
<header class="site-header"><div class="wrap">
<a class="brand" href="{e(url(lang))}">{picture(LOGO, "Al-Baha University logo" if lang == "en" else "شعار جامعة الباحة", 164, 170, eager=True)}<span class="brand-text"><span class="brand-ar" lang="ar">جامعة الباحة</span><span class="brand-en" lang="en">AL-BAHA UNIVERSITY</span></span></a>
<div class="toplinks"><a class="lang-switch" href="{e(url(other, path))}" hreflang="{other}" lang="{other}" aria-label="{e(t("switch_label", lang))}">{e(t("switch_to", lang))}</a><a class="uni-link" href="{e(SITE["university_url"])}" rel="noopener">{e(t("uni_site", lang))}</a></div>
</div></header>
<div class="lab"><div class="wrap"><p><a href="{e(url(lang))}">{e(tr(HNAME, lang))}</a> | {e(tr(SITE["tagline"], lang))}</p></div></div>""", chevron


def nav_html(lang, active):
    top = []
    home_cur = ' aria-current="page"' if active == "home" else ""
    top.append(f'<li><a href="{e(url(lang))}" aria-label="{e(tr(SEC["home"]["label"], lang))}"{home_cur}>{HOME_ICON}</a></li>')
    for s, cur, label in nav_links(lang, active, cls_top=True):
        top.append(f'<li><a href="{e(url(lang, s["path"]))}"{cur}>{e(label)}</a></li>')
    mob = "".join(f'<li><a href="{e(url(lang, s["path"]))}"{cur}>{e(label)}</a></li>' for s, cur, label in nav_links(lang, active))
    return f"""<nav class="navigation" aria-label="{e(t("main_nav", lang))}"><div class="wrap">
<ul class="desktop-nav">{"".join(top)}</ul>
<details class="mobile-menu"><summary><span class="menu-icon">{MENU_ICON}<span class="open-label">{e(t("menu", lang))}</span><span class="close-label">{e(t("close", lang))}</span></span>{HOME_ICON}</summary>
<ul class="mobile-links">{mob}</ul></details>
</div></nav>"""


def sidebar_html(lang, active, chevron):
    lis = "".join(f'<li><a href="{e(url(lang, s["path"]))}"{cur}>{e(label)}<span aria-hidden="true">{chevron}</span></a></li>'
                  for s, cur, label in nav_links(lang, active))
    return (f'<aside class="sidebar"><nav aria-label="{e(t("section_nav", lang))}"><p class="label">{e(t("academic_profile", lang))}</p>'
            f'<ul>{lis}</ul></nav></aside>')


def breadcrumbs_html(lang, crumbs):
    if not crumbs:
        return ""
    lis = []
    for i, (label, path) in enumerate(crumbs):
        if i == len(crumbs) - 1:
            lis.append(f'<li aria-current="page">{e(label)}</li>')
        else:
            lis.append(f'<li><a href="{e(url(lang, path))}">{e(label)}</a></li>')
    return f'<nav class="breadcrumbs" aria-label="{e(t("breadcrumbs", lang))}"><ol>{"".join(lis)}</ol></nav>'


def breadcrumbs_ld(lang, crumbs):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": label, "item": abs_url(lang, path)}
                                for i, (label, path) in enumerate(crumbs)]}


def footer_html(lang):
    links = "".join(f'<li><a href="{e(url(lang, SEC[k]["path"]))}">{e(tr(SEC[k]["label"], lang))}</a></li>'
                    for k in ("about", "publications", "cv", "contact"))
    return (f'<footer><div class="wrap">{e(t("footer_line", lang))}<br><small>{e(t("footer_disclaimer", lang))}</small>'
            f'<ul class="footer-links">{links}</ul><small>© {YEAR} {e(tr(NAME, lang))}</small></div></footer>')


def person_ld(lang="en", full=True):
    p = {"@type": "Person", "@id": PERSON_ID}
    if not full:
        return p
    p.update({
        "name": NAME["en"],
        "alternateName": [x for x in SITE.get("alternate_names", []) if x != NAME["en"]],
        "givenName": SITE.get("given_name"), "familyName": SITE.get("family_name"),
        "honorificPrefix": "Prof. Dr.",
        "jobTitle": SITE["job_title"]["en"],
        "description": DESCRIPTIONS["home"]["en"],
        "image": abs_asset(PHOTO + ".jpg"),
        "url": abs_url("en"),
        "email": "mailto:" + SITE["email"],
        "worksFor": {"@type": "CollegeOrUniversity", "name": SITE["university"]["en"],
                     "alternateName": SITE["university"]["ar"], "url": SITE["university_url"]},
        "affiliation": {"@type": "CollegeOrUniversity", "name": SITE["university"]["en"], "url": SITE["university_url"]},
        "alumniOf": [{"@type": "CollegeOrUniversity", "name": a["name"], "url": a["url"]} for a in PROFILE.get("alumni_of", [])],
        "knowsAbout": [a["title"]["en"] for a in INTERESTS],
        "memberOf": {"@type": "Organization", "name": "IEEE", "url": "https://www.ieee.org/"},
        "nationality": {"@type": "Country", "name": "Saudi Arabia"},
        "sameAs": [p_["url"] for p_ in PROFILES],
    })
    return p


# --------------------------------------------------------------------------- page renderer
PAGES = []  # (lang, path, indexable)


def render(lang, path, key, title, description, body, crumbs=None, ld=None, og_type="website",
           indexable=True, extra_head="", alt_exists=True, h1_in_body=True):
    other = "ar" if lang == "en" else "en"
    canonical = abs_url(lang, path)
    d = "rtl" if lang == "ar" else "ltr"
    head = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{e(title)}</title>",
        f'<meta name="description" content="{e(description)}">',
        f'<meta name="author" content="{e(tr(NAME, lang))}">',
    ]
    if indexable:
        head.append(f'<link rel="canonical" href="{e(canonical)}">')
        if alt_exists:
            head += [f'<link rel="alternate" hreflang="en" href="{e(abs_url("en", path))}">',
                     f'<link rel="alternate" hreflang="ar" href="{e(abs_url("ar", path))}">',
                     f'<link rel="alternate" hreflang="x-default" href="{e(abs_url("en", path))}">']
    else:
        head.append('<meta name="robots" content="noindex, follow">')
    head += [
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:site_name" content="{e(tr(HNAME, lang))}">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(description)}">',
        f'<meta property="og:url" content="{e(canonical)}">',
        f'<meta property="og:image" content="{e(abs_asset(PHOTO + ".jpg"))}">',
        '<meta property="og:image:width" content="512">',
        '<meta property="og:image:height" content="512">',
        f'<meta property="og:image:alt" content="{e(tr(NAME, lang))}">',
        f'<meta property="og:locale" content="{"ar_SA" if lang == "ar" else "en_US"}">',
        f'<meta property="og:locale:alternate" content="{"en_US" if lang == "ar" else "ar_SA"}">',
        '<meta name="twitter:card" content="summary">',
        f'<meta name="twitter:title" content="{e(title)}">',
        f'<meta name="twitter:description" content="{e(description)}">',
        f'<meta name="twitter:image" content="{e(abs_asset(PHOTO + ".jpg"))}">',
        '<meta name="theme-color" content="#650e20">',
        '<meta name="format-detection" content="telephone=no">',
        f'<link rel="icon" href="{e(asset("favicon.ico"))}" sizes="any">',
        f'<link rel="icon" type="image/png" sizes="32x32" href="{e(asset("assets/images/favicon-32.png"))}">',
        f'<link rel="apple-touch-icon" href="{e(asset("assets/images/apple-touch-icon.png"))}">',
        f'<link rel="manifest" href="{e(asset("site.webmanifest"))}">',
        f'<link rel="stylesheet" href="{e(asset("assets/css/style.css"))}?v={CSS_V}">',
        (f'<link rel="preload" href="{e(asset("assets/fonts/tajawal-arabic-400.woff2"))}" as="font" type="font/woff2" crossorigin>'
         if lang == "ar" else ""),
        "<script>document.documentElement.classList.add('js')</script>",
        f'<script src="{e(asset("assets/js/main.js"))}?v={JS_V}" defer></script>',
    ]
    if key == "home":
        if SITE["verification"].get("google"):
            head.append(f'<meta name="google-site-verification" content="{e(SITE["verification"]["google"])}">')
        if SITE["verification"].get("bing"):
            head.append(f'<meta name="msvalidate.01" content="{e(SITE["verification"]["bing"])}">')
    if extra_head:
        head.append(extra_head)
    lds = list(ld or [])
    if crumbs:
        lds.append(breadcrumbs_ld(lang, crumbs))
    for item in lds:
        head.append('<script type="application/ld+json">' +
                    json.dumps(item, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>")

    active = key
    header, chevron = header_html(lang, path if alt_exists else "")
    doc = f"""<!DOCTYPE html>
<html lang="{lang}" dir="{d}">
<head>
{chr(10).join(head)}
</head>
<body>
{header}
{nav_html(lang, active)}
<div class="wrap layout">
{sidebar_html(lang, active, chevron)}
<main id="main" tabindex="-1">
{breadcrumbs_html(lang, crumbs)}
{body}
</main>
</div>
{footer_html(lang)}
</body>
</html>
"""
    target = OUT / ("ar" if lang == "ar" else "") / path / "index.html" if path is not None else None
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(doc, encoding="utf-8")
    PAGES.append((lang, path, indexable and alt_exists))


def page_title(key, lang):
    return f"{tr(SEC[key]['label'], lang)} | {tr(HNAME, lang)}"


def crumbs_for(key, lang, extra=None):
    c = [(tr(SEC["home"]["label"], lang), ""), (tr(SEC[key]["label"], lang), SEC[key]["path"])]
    if extra:
        c += extra
    return c


# --------------------------------------------------------------------------- section builders
def build_home(lang):
    sel = [p for p in sorted_pubs() if p.get("selected")][:6] or sorted_pubs()[:5]
    interests = "".join(
        f'<li><h3><a href="{e(url(lang, "research/"))}#{e(a["id"])}">{e(tr(a["title"], lang))}</a></h3><p>{e(tr(a["text"], lang))}</p></li>'
        for a in INTERESTS)
    news = ""
    if NEWS:
        items = "".join(
            f'<dt>{e(n["date"])}</dt><dd>' + (f'<a href="{e(n["url"])}">{e(tr(n["text"], lang))}</a>' if n.get("url") else e(tr(n["text"], lang))) + "</dd>"
            for n in sorted(NEWS, key=lambda n: n["date"], reverse=True)[:8])
        news = f'<h2>{e(t("news", lang))}</h2><dl class="timeline">{items}</dl>'
    explore_keys = ["about", "education", "teaching", "supervision", "activities", "cv"] + \
                   [k for k in ("projects", "datasets", "code") if section_has_content(k)]
    explore = "".join(f'<li><h3><a href="{e(url(lang, SEC[k]["path"]))}">{e(tr(SEC[k]["label"], lang))}</a></h3>'
                      f'<p>{e(DESCRIPTIONS[k][lang].split(":")[0].split("—")[0].strip())}</p></li>' for k in explore_keys)
    body = f"""<h1>{e(tr(NAME, lang))}</h1>
<div class="profile-intro">
{picture(PHOTO, tr(HNAME, lang) + (" — Professor of Computer Science, Al-Baha University" if lang == "en" else " — أستاذ علوم الحاسب بجامعة الباحة"), 210, 210, "profile-photo", eager=True)}
<p class="subtitle">{e(tr(SITE["job_title"], lang))}<br>{e(tr(SITE["department"], lang))}، {e(tr(SITE["university"], lang))}</p>
<p class="lead">{e(tr(PROFILE["intro"], lang))}</p>
{profile_links(lang)}
</div>
<h2>{e(t("research_impact", lang))}</h2>
{metrics_html(lang)}
<h2>{e(t("research_interests", lang))}</h2>
<ul class="card-grid">{interests}</ul>
<h2>{e(t("selected_pubs", lang))}</h2>
<ul class="pub-list">{"".join(pub_item(p, lang) for p in sel)}</ul>
<p><a href="{e(url(lang, "publications/"))}">{e(t("all_pubs", lang))} ({len(PUBS)})</a></p>
{news}
<h2>{e(t("explore", lang))}</h2>
<ul class="card-grid">{explore}</ul>"""
    if lang == "en":
        body = body.replace("، ", ", ")
    title = (f"{HNAME['en']} | Professor of Computer Science, Al-Baha University" if lang == "en"
             else f"{HNAME['ar']} | أستاذ علوم الحاسب، جامعة الباحة")
    ld = [
        {"@context": "https://schema.org", "@type": "WebSite", "@id": WEBSITE_ID, "url": abs_url("en"),
         "name": HNAME["en"], "alternateName": HNAME["ar"], "inLanguage": ["en", "ar"],
         "publisher": {"@id": PERSON_ID}, "about": {"@id": PERSON_ID}},
        {"@context": "https://schema.org", "@type": "ProfilePage", "url": abs_url(lang), "name": title,
         "inLanguage": lang, "dateModified": LASTMOD_ISO, "isPartOf": {"@id": WEBSITE_ID},
         "mainEntity": person_ld(lang)},
    ]
    render(lang, "", "home", title, DESCRIPTIONS["home"][lang], body, ld=ld, og_type="profile")


def build_about(lang):
    paras = "".join(f"<p>{e(tr(p, lang))}</p>" for p in PROFILE["biography"])
    body = f"""<h1>{e(tr(SEC["about"]["label"], lang))}</h1>
<div class="profile-intro">
{picture(PHOTO, tr(HNAME, lang), 210, 210, "profile-photo", eager=True)}
<p class="subtitle">{e(tr(HNAME, lang))}<br>{e(tr(SITE["job_title"], lang))}، {e(tr(SITE["university"], lang))}</p>
{paras}
{profile_links(lang)}
</div>
<h2>{e(t("education", lang))}</h2>
<ul>{"".join(f"<li>{e(tr(x['degree'], lang))} — {e(tr(x['institution'], lang))} ({e(x['year'])})</li>" for x in PROFILE["education"])}</ul>
<p><a href="{e(url(lang, "cv/"))}">{e(tr(SEC["cv"]["label"], lang))}</a> · <a href="{e(url(lang, "publications/"))}">{e(tr(SEC["publications"]["label"], lang))}</a> · <a href="{e(url(lang, "contact/"))}">{e(tr(SEC["contact"]["label"], lang))}</a></p>"""
    if lang == "en":
        body = body.replace("، ", ", ")
    ld = [{"@context": "https://schema.org", "@type": "AboutPage", "url": abs_url(lang, "about/"),
           "name": page_title("about", lang), "inLanguage": lang, "isPartOf": {"@id": WEBSITE_ID},
           "mainEntity": person_ld(lang, full=False)}]
    render(lang, "about/", "about", page_title("about", lang), DESCRIPTIONS["about"][lang], body,
           crumbs=crumbs_for("about", lang), ld=ld, og_type="profile")


def build_education(lang):
    rows = "".join(f'<dt>{e(x["year"])}</dt><dd><strong>{e(tr(x["degree"], lang))}</strong><br>{e(tr(x["institution"], lang))}</dd>'
                   for x in PROFILE["education"])
    body = f"""<h1>{e(tr(SEC["education"]["label"], lang))}</h1>
<dl class="timeline">{rows}</dl>
<p><a href="{e(url(lang, "cv/"))}">{e(tr(SEC["cv"]["label"], lang))}</a> · <a href="{e(url(lang, "about/"))}">{e(tr(SEC["about"]["label"], lang))}</a></p>"""
    render(lang, "education/", "education", page_title("education", lang), DESCRIPTIONS["education"][lang], body,
           crumbs=crumbs_for("education", lang))


def build_research(lang):
    blocks = []
    for a in INTERESTS:
        related = [p for p in sorted_pubs() if a["id"] in p.get("areas", [])]
        rel = ""
        if related:
            rel = (f'<p class="notice">{e(t("related_pubs_area", lang))}: '
                   + " · ".join(f'<a href="{e(url(lang, pub_path(p)))}" lang="en" dir="ltr">{e(p["title"])}</a>' for p in related[:4])
                   + f' · <a href="{e(url(lang, "publications/"))}?area={e(a["id"])}">…</a></p>')
        blocks.append(f'<h2 id="{e(a["id"])}">{e(tr(a["title"], lang))}</h2><p>{e(tr(a["text"], lang))}</p>{rel}')
    body = (f'<h1>{e(tr(SEC["research"]["label"], lang))}</h1>' + "".join(blocks)
            + f'<h2>{e(t("research_innovation", lang))}</h2><p>{e(tr(PROFILE["research_innovation"], lang))}</p>')
    render(lang, "research/", "research", page_title("research", lang), DESCRIPTIONS["research"][lang], body,
           crumbs=crumbs_for("research", lang))


def build_publications(lang):
    pubs = sorted_pubs()
    types = sorted({p["type"] for p in pubs})
    area_opts = "".join(f'<option value="{e(a["id"])}">{e(tr(a["title"], lang))}</option>' for a in INTERESTS
                        if any(a["id"] in p.get("areas", []) for p in pubs))
    type_opts = "".join(f'<option value="{e(ty)}">{e(t(ty + "_pl", lang) if ty + "_pl" in T else t(ty, lang))}</option>' for ty in types)
    selected = [p for p in pubs if p.get("selected")]
    counts = []
    for ty in ("journal", "conference"):
        n = sum(1 for p in pubs if p["type"] == ty)
        if n:
            counts.append(f'<a href="?type={ty}">{e(t(ty + "_pl", lang))}</a>: {n}')
    scholar = next((p for p in PROFILES if p["id"] == "scholar"), None)
    intro = {"en": f"This page lists {len(pubs)} publications with full bibliographic details, DOI links and ready-to-use citations. "
                   "The complete and continuously updated record is available on Google Scholar.",
             "ar": f"تعرض هذه الصفحة {len(pubs)} أبحاث مع بياناتها الببليوغرافية الكاملة وروابط DOI وصيغ الاستشهاد الجاهزة. "
                   "ويتوفر السجل الكامل المحدّث باستمرار على Google Scholar."}[lang]
    body = f"""<h1>{e(tr(SEC["publications"]["label"], lang))}</h1>
<p>{e(intro)}</p>
{profile_links(lang, include_email=False)}
{metrics_html(lang)}
<h2>{e(t("selected_pubs", lang))}</h2>
<ul class="pub-list">{"".join(pub_item(p, lang) for p in selected)}</ul>
<h2 id="all">{e(t("full_list", lang))}</h2>
<p class="notice">{" · ".join(counts)}{" · " if counts else ""}<a href="{e(url("en", "publications/publications.bib"))}" download>{e(t("download_bibtex", lang))} ({len(pubs)})</a></p>
<form class="pub-filters js-only" role="search" onsubmit="return false">
<label>{e(t("search_title", lang))}<input type="search" id="pub-filter-title" autocomplete="off"></label>
<label>{e(t("search_venue", lang))}<input type="search" id="pub-filter-venue" autocomplete="off"></label>
<label>{e(t("area", lang))}<select id="pub-filter-area"><option value="">{e(t("all_areas", lang))}</option>{area_opts}</select></label>
<label>{e(t("type", lang))}<select id="pub-filter-type"><option value="">{e(t("all_types", lang))}</option>{type_opts}</select></label>
<label>{e(t("sort", lang))}<select id="pub-sort"><option value="year-desc">{e(t("newest", lang))}</option><option value="year-asc">{e(t("oldest", lang))}</option><option value="citations">{e(t("most_cited", lang))}</option><option value="title">{e(t("by_title", lang))}</option></select></label>
</form>
<p class="pub-count js-only" id="pub-count" aria-live="polite" data-template="{e(t("showing", lang))}"></p>
<ul class="pub-list" id="pub-list">{"".join(pub_item(p, lang, with_data=True) for p in pubs)}</ul>
<p class="pub-empty" id="pub-empty" hidden>{e(t("no_match", lang))}</p>
<p class="notice">{e(t("citation_note", lang))}.</p>"""
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "url": abs_url(lang, "publications/"),
           "name": page_title("publications", lang), "inLanguage": lang, "isPartOf": {"@id": WEBSITE_ID},
           "about": {"@id": PERSON_ID},
           "mainEntity": {"@type": "ItemList", "numberOfItems": len(pubs),
                          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": abs_url("en", pub_path(p)), "name": p["title"]}
                                              for i, p in enumerate(pubs)]}}]
    render(lang, "publications/", "publications", page_title("publications", lang), DESCRIPTIONS["publications"][lang],
           body, crumbs=crumbs_for("publications", lang), ld=ld)


def build_publication(p, lang):
    path = pub_path(p)
    ty = p["type"]
    venue_label = t("venue_journal" if ty == "journal" else "venue_conf" if ty == "conference" else "venue_other", lang)
    rows = [(t("authors", lang), authors_html(p)), (t("type", lang), e(t(ty if ty in T else "other", lang))),
            (venue_label, f'<span lang="en" dir="ltr">{e(p["venue"])}</span>'), (t("year", lang), e(p["year"]))]
    for k in ("volume", "issue"):
        if p.get(k):
            rows.append((t(k, lang), e(p[k])))
    if p.get("pages"):
        rows.append((t("pages", lang), f'<span dir="ltr">{e(pages_display(p))}</span>'))
    if p.get("article_number"):
        rows.append((t("article_number", lang), e(p["article_number"])))
    if p.get("publisher"):
        rows.append((t("publisher", lang), e(p["publisher"])))
    if p.get("doi"):
        rows.append((t("doi", lang), f'<a href="https://doi.org/{e(p["doi"])}" dir="ltr" rel="noopener">{e(p["doi"])}</a>'))
    table = "".join(f"<tr><th scope=\"row\">{e(k)}</th><td>{v}</td></tr>" for k, v in rows)
    if p.get("abstract"):
        src = f'<p class="notice">{e(p["abstract_source"])}</p>' if p.get("abstract_source") else ""
        abstract = f'<div class="abstract" lang="en" dir="ltr"><p>{e(p["abstract"])}</p></div>{src}'
    else:
        link = f"https://doi.org/{p['doi']}" if p.get("doi") else p.get("url", "")
        abstract = f'<p>{e(t("abstract_missing", lang))} <a href="{e(link)}" rel="noopener" dir="ltr">{e(link)}</a></p>'
    kw = ""
    if p.get("keywords"):
        kw = f'<h2>{e(t("keywords", lang))}</h2><p lang="en" dir="ltr">{e(", ".join(p["keywords"]))}</p>'
    areas = ""
    if p.get("areas"):
        areas = (f'<h2>{e(t("areas", lang))}</h2><ul class="profile-links">'
                 + "".join(f'<li><a href="{e(url(lang, "publications/"))}?area={e(a)}">{e(tr(AREA[a]["title"], lang))}</a></li>'
                           for a in p["areas"] if a in AREA) + "</ul>")
    cite_id = f"cite-{pub_slug(p)}"
    bib_id = f"bib-{pub_slug(p)}"
    note = f'<p class="notice">{e(t("pub_lang_note", lang))}</p>' if t("pub_lang_note", lang) else ""
    body = f"""<article>
<p><span class="badge">{e(t(ty if ty in T else "other", lang))}</span> <span dir="ltr">{e(p["year"])}</span></p>
<h1 lang="en" dir="ltr" class="en-block">{e(p["title"])}</h1>
<p class="lead en-block" lang="en" dir="ltr">{authors_html(p)}</p>
{note}
{pub_actions(p, lang, detail=False)}
<h2>{e(t("abstract", lang))}</h2>
{abstract}
{kw}
<h2>{e(t("details", lang))}</h2>
<table class="meta-table">{table}</table>
{areas}
<h2>{e(t("cite", lang))}</h2>
<p class="citation-box" id="{cite_id}" lang="en" dir="ltr">{e(apa_citation(p))}</p>
<div class="inline-actions"><button type="button" class="btn js-only" data-copy-target="{cite_id}" data-copied="{e(t("copied", lang))}">{e(t("copy_citation", lang))}</button></div>
<pre class="bibtex" id="{bib_id}">{e(bibtex(p))}</pre>
<div class="inline-actions"><a class="btn" href="{e(url("en", path) + "citation.bib")}" download="{e(pub_slug(p))}.bib">{e(t("download_bibtex", lang))}</a><button type="button" class="btn js-only" data-copy-target="{bib_id}" data-copied="{e(t("copied", lang))}">{e(t("copy_bibtex", lang))}</button></div>
<p><a href="{e(url(lang, "publications/"))}">← {e(t("back_pubs", lang))}</a></p>
</article>"""
    if lang == "ar":
        body = body.replace("← ", "→ ")
    # Google Scholar (Highwire Press) tags: on the English page only, so each paper has one indexable record.
    extra = []
    if lang == "en":
        extra.append(f'<meta name="citation_title" content="{e(p["title"])}">')
        for a in p["authors"]:
            g, f = split_name(a)
            extra.append(f'<meta name="citation_author" content="{e(f + ", " + g if g else f)}">')
        extra.append(f'<meta name="citation_publication_date" content="{e(pub_date_slash(p))}">')
        if ty == "conference":
            extra.append(f'<meta name="citation_conference_title" content="{e(p["venue"])}">')
        elif ty == "journal":
            extra.append(f'<meta name="citation_journal_title" content="{e(p["venue"])}">')
        else:
            extra.append(f'<meta name="citation_inbook_title" content="{e(p["venue"])}">')
        for k, name in (("volume", "citation_volume"), ("issue", "citation_issue"), ("publisher", "citation_publisher")):
            if p.get(k):
                extra.append(f'<meta name="{name}" content="{e(p[k])}">')
        fp, lp = page_range(p)
        if fp:
            extra.append(f'<meta name="citation_firstpage" content="{e(fp)}">')
        if lp:
            extra.append(f'<meta name="citation_lastpage" content="{e(lp)}">')
        if p.get("doi"):
            extra.append(f'<meta name="citation_doi" content="{e(p["doi"])}">')
        if pub_pdf(p):
            extra.append(f'<meta name="citation_pdf_url" content="{e(abs_asset(p["pdf"]))}">')
        extra.append(f'<meta name="citation_abstract_html_url" content="{e(abs_url("en", path))}">')
        if p.get("keywords"):
            extra.append(f'<meta name="citation_keywords" content="{e("; ".join(p["keywords"]))}">')
        extra.append('<meta name="citation_language" content="en">')
    art = {"@context": "https://schema.org", "@type": "ScholarlyArticle", "@id": abs_url("en", path) + "#article",
           "headline": p["title"][:110], "name": p["title"], "url": abs_url("en", path), "inLanguage": "en",
           "datePublished": pub_date_iso(p),
           "author": [dict({"@type": "Person", "name": a}, **({"@id": PERSON_ID, "url": abs_url("en")} if is_me(a) else {}))
                      for a in p["authors"]]}
    periodical = {"@type": "Periodical" if ty == "journal" else "Book", "name": p["venue"]}
    part = periodical
    if p.get("volume"):
        part = {"@type": "PublicationVolume", "volumeNumber": p["volume"], "isPartOf": periodical}
        if p.get("issue"):
            part = {"@type": "PublicationIssue", "issueNumber": p["issue"], "isPartOf": part}
    art["isPartOf"] = part
    fp, lp = page_range(p)
    if fp:
        art["pageStart"] = fp
    if lp:
        art["pageEnd"] = lp
    if p.get("publisher"):
        art["publisher"] = {"@type": "Organization", "name": p["publisher"]}
    if p.get("doi"):
        art["identifier"] = {"@type": "PropertyValue", "propertyID": "DOI", "value": p["doi"]}
        art["sameAs"] = [f"https://doi.org/{p['doi']}"] + ([p["url"]] if p.get("url") else [])
    if p.get("abstract"):
        art["abstract"] = p["abstract"]
    if p.get("keywords"):
        art["keywords"] = p["keywords"]
    if p.get("areas"):
        art["about"] = [AREA[a]["title"]["en"] for a in p["areas"] if a in AREA]
    if pub_pdf(p):
        art["encoding"] = {"@type": "MediaObject", "contentUrl": abs_asset(p["pdf"]), "encodingFormat": "application/pdf"}
    desc_src = p.get("abstract") or f"{p['title']}. {', '.join(p['authors'])}. {p['venue']}, {p['year']}."
    desc = desc_src if len(desc_src) <= 158 else desc_src[:155].rsplit(" ", 1)[0] + "…"
    if lang == "ar":
        desc_src = f"بحث علمي منشور في {p['venue']} عام {p['year']}: {p['title']}"
        desc = desc_src if len(desc_src) <= 158 else desc_src[:155].rsplit(" ", 1)[0] + "…"
    title = f"{p['title']} ({p['year']}) | {tr(NAME, lang)}"
    crumbs = crumbs_for("publications", lang, [(p["title"][:60] + ("…" if len(p["title"]) > 60 else ""), path)])
    render(lang, path, "publications", title, desc, body, crumbs=crumbs, ld=[art], og_type="article",
           extra_head="\n".join(extra))
    if lang == "en":
        (OUT / path / "citation.bib").write_text(bibtex(p) + "\n", encoding="utf-8")


def coming_soon(key, lang, what):
    links = " · ".join(f'<a href="{e(url(lang, SEC[k]["path"]))}">{e(tr(SEC[k]["label"], lang))}</a>'
                       for k in ("publications", "research", "contact"))
    return (f'<h1>{e(tr(SEC[key]["label"], lang))}</h1><p>{e(t("coming", lang).format(what=what[lang]))}</p>'
            f'<p>{e(t("meanwhile", lang))} {links}</p>')


def build_projects(lang):
    if not PROJECTS:
        body = coming_soon("projects", lang, {"en": "research projects", "ar": "المشروعات البحثية"})
        render(lang, "projects/", "projects", page_title("projects", lang), DESCRIPTIONS["projects"][lang], body,
               crumbs=crumbs_for("projects", lang), indexable=False)
        return
    blocks = []
    for pr in PROJECTS:
        meta = [x for x in (pr.get("period"), tr(pr.get("role"), lang), tr(pr.get("funder"), lang), tr(pr.get("status"), lang)) if x]
        links = "".join(f'<a href="{e(l["url"])}" rel="noopener">{e(tr(l["label"], lang))}</a>' for l in pr.get("links", []))
        rel = [p for p in PUBS if pub_slug(p) in pr.get("publications", [])]
        relh = ""
        if rel:
            relh = f'<p class="notice">{e(t("related_pubs", lang))}: ' + " · ".join(
                f'<a href="{e(url(lang, pub_path(p)))}" lang="en" dir="ltr">{e(p["title"])}</a>' for p in rel) + "</p>"
        blocks.append(f'<h2 id="{e(pr.get("slug", ""))}">{e(tr(pr["title"], lang))}</h2>'
                      f'<p class="notice">{" · ".join(e(m) for m in meta)}</p><p>{e(tr(pr.get("summary"), lang))}</p>'
                      + (f'<div class="pub-actions">{links}</div>' if links else "") + relh)
    body = f'<h1>{e(tr(SEC["projects"]["label"], lang))}</h1>' + "".join(blocks)
    render(lang, "projects/", "projects", page_title("projects", lang), DESCRIPTIONS["projects"][lang], body,
           crumbs=crumbs_for("projects", lang))


def build_code(lang):
    if not REPOS:
        body = coming_soon("code", lang, {"en": "source code repositories and algorithms", "ar": "الأكواد البرمجية والخوارزميات"})
        render(lang, "code/", "code", page_title("code", lang), DESCRIPTIONS["code"][lang], body,
               crumbs=crumbs_for("code", lang), indexable=False)
        return
    blocks = []
    lds = []
    for r in REPOS:
        meta = [x for x in (r.get("language"), r.get("license")) if x]
        rel = [p for p in PUBS if pub_slug(p) in r.get("publications", [])]
        relh = ""
        if rel:
            relh = f'<p class="notice">{e(t("related_pubs", lang))}: ' + " · ".join(
                f'<a href="{e(url(lang, pub_path(p)))}" lang="en" dir="ltr">{e(p["title"])}</a>' for p in rel) + "</p>"
        blocks.append(f'<h2>{e(tr(r.get("title") or r["name"], lang))}</h2><p>{e(tr(r.get("description"), lang))}</p>'
                      f'<p class="notice">{" · ".join(e(m) for m in meta)}</p>'
                      f'<div class="pub-actions"><a href="{e(r["url"])}" rel="noopener">{e(t("repository", lang))}</a>'
                      + (f'<a href="https://doi.org/{e(r["doi"])}" rel="noopener">DOI</a>' if r.get("doi") else "") + "</div>" + relh)
        lds.append({"@context": "https://schema.org", "@type": "SoftwareSourceCode", "name": tr(r.get("title") or r["name"], "en"),
                    "description": tr(r.get("description"), "en"), "codeRepository": r["url"],
                    "programmingLanguage": r.get("language"), "license": r.get("license"), "author": {"@id": PERSON_ID}})
    body = f'<h1>{e(tr(SEC["code"]["label"], lang))}</h1>' + "".join(blocks)
    render(lang, "code/", "code", page_title("code", lang), DESCRIPTIONS["code"][lang], body,
           crumbs=crumbs_for("code", lang), ld=lds)


def table_html(tbl, lang):
    if not tbl or not tbl.get("rows"):
        return ""
    cap = f"<caption>{e(tr(tbl.get('caption'), lang))}</caption>" if tbl.get("caption") else ""
    head = "".join(f'<th scope="col">{e(h)}</th>' for h in tbl.get("headers", []))
    rows = "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in row) + "</tr>" for row in tbl["rows"])
    return f'<div class="table-scroll" tabindex="0"><table class="data-table">{cap}<thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def build_datasets(lang):
    if not DATASETS:
        body = coming_soon("datasets", lang, {"en": "research datasets, with documentation, licences and download links",
                                              "ar": "مجموعات البيانات البحثية مع توثيقها وتراخيصها وروابط تحميلها"})
        render(lang, "datasets/", "datasets", page_title("datasets", lang), DESCRIPTIONS["datasets"][lang], body,
               crumbs=crumbs_for("datasets", lang), indexable=False)
        return
    cards = "".join(f'<li><h3><a href="{e(url(lang, "datasets/" + d["slug"] + "/"))}">{e(tr(d["title"], lang))}</a></h3>'
                    f'<p>{e(tr(d.get("short"), lang))}</p><p class="notice">{e(t("version", lang))} {e(d.get("version", ""))}'
                    f' · {e(d.get("date_published", ""))}</p></li>' for d in DATASETS)
    body = f'<h1>{e(tr(SEC["datasets"]["label"], lang))}</h1><ul class="card-grid">{cards}</ul>'
    render(lang, "datasets/", "datasets", page_title("datasets", lang), DESCRIPTIONS["datasets"][lang], body,
           crumbs=crumbs_for("datasets", lang))
    for d in DATASETS:
        build_dataset(d, lang)


def build_dataset(d, lang):
    path = f"datasets/{d['slug']}/"
    parts, toc = [], []
    for key, label in DATASET_PARTS:
        v = d.get(key)
        if key == "license":
            v = d.get("license")
        if not v:
            continue
        h = f'<h2 id="{key}">{e(tr(label, lang))}</h2>'
        if key in ("overview", "motivation", "methodology"):
            content = "".join(f"<p>{e(x)}</p>" for x in tr(v, lang).split("\n\n"))
        elif key == "contributions":
            content = "<ul>" + "".join(f"<li>{e(tr(x, lang))}</li>" for x in v) + "</ul>"
        elif key == "architecture":
            content = f"<p>{e(tr(v.get('text'), lang))}</p>" if v.get("text") else ""
            if exists(v.get("image", "")):
                content += (f'<figure class="figure"><img src="{e(asset(v["image"]))}" alt="{e(tr(v.get("image_alt"), lang))}" loading="lazy">'
                            f'<figcaption>{e(tr(v.get("image_alt"), lang))}</figcaption></figure>')
        elif key in ("distribution", "features", "statistics", "benchmarks"):
            content = table_html(v, lang)
        elif key in ("downloads", "source_code"):
            content = '<ul>' + "".join(
                f'<li><a href="{e(x["url"])}" rel="noopener">{e(tr(x["label"], lang))}</a>'
                + (f' <span class="notice">({e(", ".join(y for y in (x.get("format"), x.get("size")) if y))})</span>' if x.get("format") or x.get("size") else "")
                + "</li>" for x in v) + "</ul>"
        elif key == "citation":
            content = f'<p class="citation-box" id="cite-ds" lang="en" dir="ltr">{e(v)}</p>'
            if d.get("bibtex"):
                content += f'<pre class="bibtex" id="bib-ds">{e(d["bibtex"])}</pre>'
                content += f'<div class="inline-actions"><button type="button" class="btn js-only" data-copy-target="bib-ds" data-copied="{e(t("copied", lang))}">{e(t("copy_bibtex", lang))}</button></div>'
        elif key == "license":
            content = f'<p><a href="{e(v.get("url", ""))}" rel="license noopener">{e(v.get("name", ""))}</a></p>'
        elif key == "version_history":
            content = '<dl class="timeline">' + "".join(
                f'<dt>{e(x["version"])} · {e(x.get("date", ""))}</dt><dd>{e(tr(x.get("notes"), lang))}</dd>' for x in v) + "</dl>"
        else:
            content = ""
        if content:
            parts.append(h + content)
            toc.append(f'<li><a href="#{key}">{e(tr(label, lang))}</a></li>')
    meta = []
    if d.get("version"):
        meta.append(f'{e(t("version", lang))} {e(d["version"])}')
    if d.get("date_published"):
        meta.append(f'{e(t("published", lang))} {e(d["date_published"])}')
    if d.get("doi"):
        meta.append(f'DOI <a href="https://doi.org/{e(d["doi"])}" dir="ltr">{e(d["doi"])}</a>')
    rel = [p for p in PUBS if pub_slug(p) in d.get("publications", [])]
    relh = ""
    if rel:
        relh = f'<h2>{e(t("related_pubs", lang))}</h2><ul class="pub-list">' + "".join(pub_item(p, lang) for p in rel) + "</ul>"
    body = (f'<h1>{e(tr(d["title"], lang))}</h1><p class="subtitle">{e(tr(d.get("short"), lang))}</p>'
            f'<p class="notice">{" · ".join(meta)}</p>'
            f'<nav class="dataset-toc" aria-label="{e(t("dataset_sections", lang))}"><strong>{e(t("dataset_sections", lang))}</strong><ol>{"".join(toc)}</ol></nav>'
            + "".join(parts) + relh)
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": tr(d["title"], "en"),
          "description": tr(d.get("overview") or d.get("short"), "en")[:4900] or tr(d["title"], "en"),
          "url": abs_url("en", path), "creator": [{"@type": "Person", "name": c, **({"@id": PERSON_ID} if is_me(c) or c == NAME["en"] else {})}
                                                   for c in d.get("creators", [NAME["en"]])],
          "keywords": d.get("keywords", []), "version": d.get("version"), "datePublished": d.get("date_published"),
          "isAccessibleForFree": True}
    if d.get("doi"):
        ld["identifier"] = f"https://doi.org/{d['doi']}"
        ld["sameAs"] = f"https://doi.org/{d['doi']}"
    if d.get("license"):
        ld["license"] = d["license"].get("url") or d["license"].get("name")
    if d.get("citation"):
        ld["citation"] = d["citation"]
    if d.get("downloads"):
        ld["distribution"] = [{"@type": "DataDownload", "contentUrl": x["url"], "encodingFormat": x.get("format", ""),
                               "name": tr(x["label"], "en")} for x in d["downloads"]]
    title = f"{tr(d['title'], lang)} | {tr(SEC['datasets']['label'], lang)} | {tr(NAME, lang)}"
    desc = tr(d.get("short"), lang)[:158]
    render(lang, path, "datasets", title, desc, body,
           crumbs=crumbs_for("datasets", lang, [(tr(d["title"], lang), path)]), ld=[ld])


def build_teaching(lang):
    te = PROFILE["teaching"]
    body = f"""<h1>{e(tr(SEC["teaching"]["label"], lang))}</h1>
<p>{e(tr(te["intro"], lang))}</p>
<ul class="card-grid">{"".join(f"<li><h3>{e(tr(c, lang))}</h3></li>" for c in te["courses"])}</ul>
<p>{e(tr(te.get("earlier"), lang))}</p>
{submission_link_html(lang)}
<p><a href="{e(url(lang, "supervision/"))}">{e(tr(SEC["supervision"]["label"], lang))}</a> · <a href="{e(url(lang, "cv/"))}">{e(tr(SEC["cv"]["label"], lang))}</a></p>"""
    render(lang, "teaching/", "teaching", page_title("teaching", lang), DESCRIPTIONS["teaching"][lang], body,
           crumbs=crumbs_for("teaching", lang))


def submission_link_html(lang):
    sub = PROFILE["teaching"].get("submission")
    if not sub:
        return ""
    return f'<p><a class="btn btn-primary" href="{e(url(lang, sub["path"]))}">{e(tr(sub["link_label"], lang))}</a></p>'


def build_submission(lang):
    """Course-section chooser: each section links to its own submission form (no data is collected here)."""
    sub = PROFILE["teaching"].get("submission")
    if not sub:
        return
    steps = "".join(f"<li>{e(tr(s, lang))}</li>" for s in sub["steps"])
    courses = []
    for c in sub["courses"]:
        cards = "".join(
            f'<li><a href="{e(s["url"])}" target="_blank" rel="noopener"><h3>{e(s["section"])}</h3>'
            f'<p>{e(tr(sub["crn_label"], lang))} {e(s["crn"])}</p></a></li>'
            for s in c["sections"])
        courses.append(f'<h2>{e(c["code"])}</h2>\n<ul class="card-grid">{cards}</ul>')
    body = f"""<h1>{e(tr(sub["title"], lang))}</h1>
<p>{e(tr(sub["intro"], lang))}</p>
<ol>{steps}</ol>
{chr(10).join(courses)}
<p class="notice">{e(tr(sub["note"], lang))}</p>"""
    title = f"{tr(sub['title'], lang)} | {tr(HNAME, lang)}"
    # A student utility page: kept out of search results and the sitemap; reached from the Teaching page.
    render(lang, sub["path"], "teaching", title, tr(sub["description"], lang), body,
           crumbs=crumbs_for("teaching", lang, [(tr(sub["title"], lang), sub["path"])]), indexable=False)


def build_supervision(lang):
    sv = PROFILE["supervision"]
    areas = "".join(f'<li><a href="{e(url(lang, "research/"))}#{e(a["id"])}">{e(tr(a["title"], lang))}</a></li>' for a in INTERESTS)
    theses = ""
    if sv.get("theses"):
        rows = "".join(f'<dt>{e(x.get("year", ""))}</dt><dd><strong>{e(tr(x["title"], lang))}</strong><br>'
                       f'{e(x.get("student", ""))} · {e(tr(x.get("degree"), lang))} · {e(tr(x.get("role"), lang))}</dd>' for x in sv["theses"])
        theses = f'<h2>{e(t("theses", lang))}</h2><dl class="timeline">{rows}</dl>'
    body = (f'<h1>{e(tr(SEC["supervision"]["label"], lang))}</h1><p>{e(tr(sv["text"], lang))}</p>'
            f'<h2>{e(tr(sv["areas_intro"], lang)).rstrip(":")}</h2><ul>{areas}</ul>{theses}')
    render(lang, "supervision/", "supervision", page_title("supervision", lang), DESCRIPTIONS["supervision"][lang], body,
           crumbs=crumbs_for("supervision", lang))


def leadership_dl(lang):
    return '<dl class="timeline">' + "".join(f'<dt>{e(x["period"])}</dt><dd>{e(tr(x["title"], lang))}</dd>'
                                              for x in PROFILE["leadership"]) + "</dl>"


def build_activities(lang):
    act = PROFILE["activities"]
    lst = lambda xs: "<ul>" + "".join(f"<li>{e(tr(x, lang))}</li>" for x in xs) + "</ul>"
    body = (f'<h1>{e(tr(SEC["activities"]["label"], lang))}</h1>'
            f'<h2>{e(t("leadership", lang))}</h2>{leadership_dl(lang)}'
            f'<h2>{e(t("memberships", lang))}</h2>{lst(act["memberships"])}'
            f'<h2>{e(t("editorial", lang))}</h2>{lst(act["editorial"])}'
            + (f'<h2>{e(t("recognition", lang))}</h2>{lst(act["recognition"])}' if act.get("recognition") else ""))
    render(lang, "activities/", "activities", page_title("activities", lang), DESCRIPTIONS["activities"][lang], body,
           crumbs=crumbs_for("activities", lang))


def build_cv(lang):
    pdf = tr(SITE.get("cv_pdf"), lang)
    if not exists(pdf):
        pdf = SITE.get("cv_pdf", {}).get("en", "") if exists(SITE.get("cv_pdf", {}).get("en", "")) else ""
    dl = f'<p><a class="btn btn-primary" href="{e(asset(pdf))}">{e(t("download_cv", lang))}</a></p>' if pdf else ""
    appts = "".join(f'<dt>{e(tr(x["period"], lang))}</dt><dd><strong>{e(tr(x["title"], lang))}</strong><br>{e(tr(x["org"], lang))}</dd>'
                    for x in PROFILE["appointments"])
    act = PROFILE["activities"]
    service = act["memberships"] + act["editorial"] + act.get("recognition", [])
    body = f"""<h1>{e(tr(SEC["cv"]["label"], lang))}</h1>
<p class="subtitle">{e(tr(HNAME, lang))}<br>{e(tr(SITE["job_title"], lang))}، {e(tr(SITE["university"], lang))}</p>
{dl}
<h2>{e(t("education", lang))}</h2>
<ul>{"".join(f"<li>{e(tr(x['degree'], lang))} — {e(tr(x['institution'], lang))} ({e(x['year'])})</li>" for x in PROFILE["education"])}</ul>
<h2>{e(t("appointments", lang))}</h2>
<dl class="timeline">{appts}</dl>
<h2>{e(t("leadership", lang))}</h2>
{leadership_dl(lang)}
<h2>{e(t("memberships_service", lang))}</h2>
<ul>{"".join(f"<li>{e(tr(x, lang))}</li>" for x in service)}</ul>
<h2>{e(t("research_interests", lang))}</h2>
<ul>{"".join(f"<li>{e(tr(a['title'], lang))}</li>" for a in INTERESTS)}</ul>
<h2>{e(t("selected_pubs", lang))}</h2>
<ol class="en-block" lang="en" dir="ltr">{"".join(f'<li>{e(apa_citation(p))} <a href="{e(url(lang, pub_path(p)))}">[{e(t("details", "en"))}]</a></li>' for p in sorted_pubs() if p.get("selected"))}</ol>
<p><a href="{e(url(lang, "publications/"))}">{e(t("all_pubs", lang))}</a></p>"""
    if lang == "en":
        body = body.replace("، ", ", ")
    render(lang, "cv/", "cv", page_title("cv", lang), DESCRIPTIONS["cv"][lang], body, crumbs=crumbs_for("cv", lang))


def build_contact(lang):
    phone = ""
    if SITE.get("phone"):
        phone = f'<br>{e(t("mobile", lang))}: <a dir="ltr" href="tel:{e(SITE["phone"])}">{e(SITE["phone_display"])}</a>'
    body = f"""<h1>{e(tr(SEC["contact"]["label"], lang))}</h1>
<p><strong>{e(tr(HNAME, lang))}</strong><br>{e(tr(SITE["job_title"], lang))}<br>{e(tr(SITE["department"], lang))}<br>{e(tr(SITE["university"], lang))}، {e(tr(SITE["country"], lang))}</p>
<p>{e(t("university_email", lang))}: <a dir="ltr" href="mailto:{e(SITE["email"])}">{e(SITE["email"])}</a>{phone}</p>
<h2>{e(t("academic_profiles", lang))}</h2>
{profile_links(lang, include_email=False)}"""
    if lang == "en":
        body = body.replace("، ", ", ")
    ld = [{"@context": "https://schema.org", "@type": "ContactPage", "url": abs_url(lang, "contact/"),
           "name": page_title("contact", lang), "inLanguage": lang, "isPartOf": {"@id": WEBSITE_ID},
           "mainEntity": person_ld(lang, full=False)}]
    render(lang, "contact/", "contact", page_title("contact", lang), DESCRIPTIONS["contact"][lang], body,
           crumbs=crumbs_for("contact", lang), ld=ld)


def build_404():
    links_en = " · ".join(f'<a href="{e(url("en", SEC[k]["path"]))}">{e(SEC[k]["label"]["en"])}</a>' for k in ("home", "publications", "contact"))
    links_ar = " · ".join(f'<a href="{e(url("ar", SEC[k]["path"]))}">{e(SEC[k]["label"]["ar"])}</a>' for k in ("home", "publications", "contact"))
    body = (f'<h1>{e(T["not_found_title"]["en"])} <span lang="ar" dir="rtl">/ {e(T["not_found_title"]["ar"])}</span></h1>'
            f'<p>The page you requested does not exist or has moved. {links_en}</p>'
            f'<p lang="ar" dir="rtl">الصفحة المطلوبة غير موجودة أو تم نقلها. {links_ar}</p>')
    render("en", "__404__/", "home", f"404 — {T['not_found_title']['en']} | {HNAME['en']}",
           "The requested page was not found on the academic website of Prof. Adil Fahad Alorabi. / الصفحة غير موجودة.", body, indexable=False, alt_exists=False)
    src = OUT / "__404__" / "index.html"
    (OUT / "404.html").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    shutil.rmtree(OUT / "__404__")
    PAGES.pop()


# --------------------------------------------------------------------------- site files
def write_sitemap():
    pairs = sorted({p for (_, p, idx) in PAGES if idx})
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for path in pairs:
        for lang in LANGS:
            out.append("  <url>")
            out.append(f"    <loc>{e(abs_url(lang, path))}</loc>")
            out.append(f"    <lastmod>{LASTMOD}</lastmod>")
            for alt in LANGS:
                out.append(f'    <xhtml:link rel="alternate" hreflang="{alt}" href="{e(abs_url(alt, path))}"/>')
            out.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{e(abs_url("en", path))}"/>')
            out.append("  </url>")
    out.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(out) + "\n", encoding="utf-8")


def write_misc():
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {ORIGIN}{PREFIX}/sitemap.xml\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    manifest = {"name": HNAME["en"], "short_name": NAME["en"], "lang": "en", "start_url": f"{PREFIX}/",
                "display": "browser", "background_color": "#ffffff", "theme_color": "#650e20",
                "icons": [{"src": asset("assets/images/icon-192.png"), "sizes": "192x192", "type": "image/png"}]}
    (OUT / "site.webmanifest").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    allbib = "\n\n".join(bibtex(p) for p in sorted_pubs())
    (OUT / "publications").mkdir(parents=True, exist_ok=True)
    (OUT / "publications" / "publications.bib").write_text(allbib + "\n", encoding="utf-8")
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    shutil.copy2(ROOT / "favicon.ico", OUT / "favicon.ico")
    if (ROOT / "CNAME").exists():
        shutil.copy2(ROOT / "CNAME", OUT / "CNAME")
    # Search-engine verification files (e.g. googleXXXX.html, BingSiteAuth.xml) dropped in content/verification/
    ver = CONTENT / "verification"
    if ver.is_dir():
        for f in ver.iterdir():
            if f.is_file() and not f.name.startswith((".", "_", "README")):
                shutil.copy2(f, OUT / f.name)


def validate_content():
    slugs = set()
    for p in PUBS:
        for k in ("title", "authors", "year", "type", "venue"):
            if not p.get(k):
                fail(f"publication {p.get('title', '?')!r} is missing '{k}'")
        s = pub_slug(p)
        if s in slugs:
            fail(f"duplicate publication slug {s!r}")
        slugs.add(s)
        for a in p.get("areas", []):
            if a not in AREA:
                fail(f"publication {s!r}: unknown area {a!r} (use an id from profile.json research_interests)")
        if p.get("pdf") and not exists(p["pdf"]):
            print(f"WARNING: PDF not found for {s}: {p['pdf']}", file=sys.stderr)
    for d in DATASETS:
        if not d.get("slug") or not d.get("title"):
            fail("every dataset needs 'slug' and 'title'")


def main():
    validate_content()
    OUT.mkdir(exist_ok=True)
    for child in OUT.iterdir():  # empty the folder (keeps it usable while a preview server runs in it)
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    for lang in LANGS:
        build_home(lang)
        build_about(lang)
        build_education(lang)
        build_research(lang)
        build_publications(lang)
        for p in PUBS:
            build_publication(p, lang)
        build_projects(lang)
        build_datasets(lang)
        build_code(lang)
        build_teaching(lang)
        build_submission(lang)
        build_supervision(lang)
        build_activities(lang)
        build_cv(lang)
        build_contact(lang)
    build_404()
    write_sitemap()
    write_misc()
    n_idx = sum(1 for p in PAGES if p[2])
    print(f"Built {len(PAGES)} pages ({n_idx} indexable) into {OUT.relative_to(ROOT)}/ for {BASE_URL}")

    if "--serve" in sys.argv:
        import functools
        import http.server
        port = 8000
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
        print(f"Preview: http://localhost:{port}{PREFIX}/   (Ctrl+C to stop)")
        if PREFIX:
            print("Note: base_url has a sub-path; preview with SITE_URL=http://localhost:8000 for local links.")
        http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()


if __name__ == "__main__":
    main()
