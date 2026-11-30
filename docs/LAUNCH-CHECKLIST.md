# قائمة الإطلاق والفهرسة — Launch & Indexing Checklist

تُنفَّذ هذه الخطوات **بحسابات صاحب الموقع** (GitHub وGoogle وMicrosoft). لا يمكن للمطوّر تنفيذها نيابةً عنه،
لأنها تتطلب تسجيل الدخول وإثبات الملكية. استبدل `USERNAME` باسم حسابك في GitHub.

## أ. النشر على GitHub Pages
- [ ] إنشاء مستودع عام باسم `ProfAdilFahad.github.io` ورفع ملفات المشروع (انظر README › 3).
- [ ] Settings → Pages → Source = **GitHub Actions**.
- [ ] نجاح workflow «Build and deploy website» في تبويب Actions (العلامة الخضراء).
- [ ] تفعيل **Enforce HTTPS**.
- [ ] فتح `https://profadilfahad.github.io/` و`https://profadilfahad.github.io/ar/` والتأكد من ظهور الصورة والشعار وعمل زر اللغة.
- [ ] فتح `https://profadilfahad.github.io/sitemap.xml` و`/robots.txt`.

## ب. Google Search Console — https://search.google.com/search-console
1. [ ] Add property → **URL prefix** → `https://profadilfahad.github.io/`.
2. [ ] إثبات الملكية بإحدى طريقتين:
   - **HTML tag:** انسخ قيمة `content` فقط وضعها في `content/site.json → verification.google`، ثم انتظر انتهاء البناء واضغط Verify.
   - **HTML file:** ضع الملف `googleXXXX.html` في `content/verification/`، ثم انتظر انتهاء البناء واضغط Verify.
3. [ ] Sitemaps → أدخل `sitemap.xml` → Submit (يجب أن تظهر الحالة Success ويُكتشف 30 رابطًا حاليًا).
4. [ ] **URL Inspection** للصفحات الآتية، ثم **Test live URL** ثم **Request indexing**:
   - `/` و`/ar/`
   - `/publications/` و`/ar/publications/`
   - `/about/` و`/cv/`
   - صفحة كل بحث: `/publications/<slug>/`
5. [ ] في نتيجة Live test تأكد من أن «Page can be indexed» وأن لقطة الصفحة تعرض المحتوى، أي أن Googlebot يصل إليه.
6. [ ] بعد عدة أيام راجع **Pages (Page indexing)** وعالج أي حالة مثل «Crawled – currently not indexed» أو «Duplicate».
   الصفحات الفارغة (projects/datasets/code) معلَّمة noindex عمدًا إلى حين إضافة محتواها.
7. [ ] راجع **Performance** شهريًا، والتقارير الخاصة بالصفحات العربية والإنجليزية (فلتر Page يحتوي `/ar/`).
8. [ ] اختبر البيانات المنظمة: https://search.google.com/test/rich-results و https://validator.schema.org

## ج. Bing Webmaster Tools — https://www.bing.com/webmasters
- [ ] **Import from Google Search Console** (الأسرع)، أو أضف الموقع يدويًا وأثبت ملكيته عبر:
  وسم `msvalidate.01` في `content/site.json → verification.bing`، أو ملف `BingSiteAuth.xml` في `content/verification/`.
- [ ] Sitemaps → Submit `https://profadilfahad.github.io/sitemap.xml`.
- [ ] URL Submission للصفحة الرئيسية وصفحة الأبحاث.

## د. Google Scholar والحسابات العلمية
- [ ] افتح ملفك في Google Scholar (`https://scholar.google.com/citations?user=0_lpixgAAAAJ`) وتأكد أنه
      ملفك وأن الرابط يعمل. **لم يتمكن المطوّر من التحقق آليًا** لأن Google Scholar لا يسمح بالطلبات الآلية.
- [ ] Edit profile (أيقونة القلم) → **Homepage** → `https://profadilfahad.github.io/` → Save.
- [ ] أرسل روابط الحسابات الأخرى عند توفرها إلى `content/site.json → profiles`
      (ORCID، Scopus Author ID، Web of Science ResearcherID، dblp، GitHub، الصفحة الجامعية).
- [ ] في ORCID وResearchGate وصفحة الجامعة أضف رابط الموقع في خانة Website، فهذه روابط خلفية موثوقة تساعد في الفهرسة.
- [ ] صدّر جميع أبحاثك من Google Scholar بصيغة BibTeX، ثم استوردها بالأمر `tools/import_bibtex.py` (انظر README › 4)،
      وأضف إلى كل بحث رابط DOI ورابط الناشر والمجال البحثي.

### تهيئة صفحات الأبحاث لفهرسة Google Scholar (مطبَّقة)
- صفحة مستقلة لكل بحث على `/publications/<slug>/`، متاحة دون تسجيل دخول.
- وسوم `citation_title` و`citation_author` (وسم مستقل لكل مؤلف بالترتيب) و`citation_publication_date` و
  `citation_journal_title` أو `citation_conference_title` و`citation_volume/issue/firstpage/lastpage` و`citation_doi`،
  إضافةً إلى `citation_pdf_url` عند رفع ملف PDF.
- تقتصر وسوم citation على النسخة الإنجليزية لكل بحث، حتى لا يرى Scholar نسختين مكررتين من البحث نفسه.
- الملخص الكامل منشور فقط حيث يسمح الترخيص بذلك (حاليًا البحث المنشور بترخيص CC BY 4.0). أما بقية الأبحاث فتربط بصفحة الناشر.
  لتحسين فرص الفهرسة أضف ملخصات مسموحًا بنشرها، أو ملفات PDF للنسخ المقبولة للمؤلف (Accepted Manuscript) إن كانت سياسة الناشر تسمح بذلك.
- ملاحظة: قبول الصفحات في Google Scholar يخضع لسياساته. وبما أن هذه الأبحاث مفهرسة مسبقًا لدى الناشرين،
  فالفائدة الأساسية هي ربط النسخ وتعزيز الملف الشخصي.

## هـ. بعد كل تحديث
- [ ] تأكد من نجاح workflow في تبويب Actions.
- [ ] عند إضافة أبحاث جديدة: URL Inspection → Request indexing لصفحاتها. يُحدَّث ملف sitemap.xml تلقائيًا مع كل بناء، ويعيد Google قراءته دوريًا.
