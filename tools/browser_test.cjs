/* Optional browser test: responsive layout, RTL/LTR, mobile menu, images, JavaScript disabled.
 *
 *   npm install puppeteer-core            (once, anywhere; uses your installed Edge or Chrome)
 *   python tools/build.py --serve         (in another terminal; SITE_URL=http://localhost:8000)
 *   node tools/browser_test.cjs [http://localhost:8000] [screenshot-dir]
 *
 * Set BROWSER=/path/to/chrome-or-edge if auto-detection fails.
 */
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer-core');

const BASE = (process.argv[2] || 'http://localhost:8000').replace(/\/$/, '');
const SHOTS = process.argv[3] || '';
const CANDIDATES = [
  process.env.BROWSER,
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
  '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
].filter(Boolean);

const DEVICES = [
  { name: 'iPhone-SE', width: 375, height: 667, dpr: 2, mobile: true, ua: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' },
  { name: 'iPhone-15', width: 393, height: 852, dpr: 3, mobile: true, ua: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' },
  { name: 'Galaxy-S20', width: 360, height: 800, dpr: 3, mobile: true, ua: 'Mozilla/5.0 (Linux; Android 13; SM-G981B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36' },
  { name: 'Pixel-7', width: 412, height: 915, dpr: 2.6, mobile: true, ua: 'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36' },
  { name: 'iPad-Air', width: 820, height: 1180, dpr: 2, mobile: true, ua: 'Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' },
  { name: 'Laptop', width: 1366, height: 768, dpr: 1, mobile: false },
  { name: 'Desktop', width: 1920, height: 1080, dpr: 1, mobile: false },
];

async function pagesFromSitemap() {
  const res = await fetch(BASE + '/sitemap.xml');
  const xml = await res.text();
  const locs = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => new URL(m[1]).pathname);
  // add the noindex placeholder pages and the 404 page as well
  for (const p of ['/projects/', '/datasets/', '/code/', '/ar/projects/', '/ar/datasets/', '/ar/code/', '/404.html'])
    if (!locs.includes(p)) locs.push(p);
  return locs;
}

(async () => {
  const exe = CANDIDATES.find(p => fs.existsSync(p));
  if (!exe) { console.error('No Chrome/Edge found; set BROWSER=...'); process.exit(2); }
  const browser = await puppeteer.launch({ executablePath: exe, headless: true, args: ['--no-sandbox'] });
  const paths = await pagesFromSitemap();
  const failures = [];
  let checks = 0;
  const summary = {};

  for (const js of [true, false]) {
    for (const dev of DEVICES) {
      const page = await browser.newPage();
      await page.setJavaScriptEnabled(js);
      await page.setViewport({ width: dev.width, height: dev.height, deviceScaleFactor: dev.dpr, isMobile: dev.mobile, hasTouch: dev.mobile });
      if (dev.ua) await page.setUserAgent(dev.ua);
      for (const p of paths) {
        const errors = [];
        page.removeAllListeners('pageerror');
        page.on('pageerror', err => errors.push(String(err)));
        const resp = await page.goto(BASE + p, { waitUntil: 'load' });
        const r = await page.evaluate(() => {
          const main = document.querySelector('main');
          const rect = main ? main.getBoundingClientRect() : null;
          const imgs = [...document.images].map(i => ({ src: i.currentSrc || i.src, ok: i.complete && i.naturalWidth > 0 }));
          const vis = el => el && getComputedStyle(el).display !== 'none' && el.getBoundingClientRect().height > 0;
          const sidebar = document.querySelector('.sidebar');
          const sb = sidebar ? sidebar.getBoundingClientRect() : null;
          return {
            lang: document.documentElement.lang, dir: document.documentElement.dir,
            scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
            mainVisible: !!rect && rect.height > 50 && rect.width > 200 && getComputedStyle(main).display !== 'none' && getComputedStyle(main).visibility !== 'hidden',
            mainText: main ? main.innerText.trim().length : 0,
            h1: document.querySelectorAll('h1').length,
            imgs,
            desktopNav: vis(document.querySelector('.desktop-nav')),
            mobileMenu: vis(document.querySelector('.mobile-menu')),
            sidebarVisible: vis(sidebar),
            sidebarSide: sb ? (sb.left + sb.width / 2 < window.innerWidth / 2 ? 'left' : 'right') : null,
            langHref: (document.querySelector('.lang-switch') || {}).getAttribute ? document.querySelector('.lang-switch').getAttribute('href') : null,
            photoCentered: (() => { const ph = document.querySelector('.profile-photo'); if (!ph) return null; const b = ph.getBoundingClientRect(); return Math.abs((b.left + b.width / 2) - window.innerWidth / 2) < 6; })(),
            smallTargets: [...document.querySelectorAll('.navigation a, .sidebar a, .lang-switch, .profile-links a, .mobile-menu summary')]
              .filter(a => { const b = a.getBoundingClientRect(); return b.width > 0 && b.height > 0 && (b.height < 24 || b.width < 24); }).length,
          };
        });
        checks++;
        const tag = `${js ? 'JS' : 'noJS'} ${dev.name} ${p}`;
        const fail = m => failures.push(`${tag}: ${m}`);
        if (p !== '/404.html' && ![200, 304].includes(resp.status())) fail(`HTTP ${resp.status()}`);
        if (r.scrollW > r.innerW + 1) fail(`horizontal overflow ${r.scrollW}px > ${r.innerW}px`);
        if (!r.mainVisible || r.mainText < 40) fail('main content not visible');
        if (r.h1 !== 1) fail(`${r.h1} <h1> elements`);
        const isAr = p.startsWith('/ar/');
        if (p !== '/404.html' && (r.lang !== (isAr ? 'ar' : 'en') || r.dir !== (isAr ? 'rtl' : 'ltr'))) fail(`lang/dir ${r.lang}/${r.dir}`);
        r.imgs.filter(i => !i.ok).forEach(i => fail(`image not loaded ${i.src}`));
        const phone = dev.width <= 760;
        if (phone && (!r.mobileMenu || r.desktopNav || r.sidebarVisible)) fail('mobile navigation state wrong');
        if (!phone && (r.mobileMenu || !r.desktopNav || !r.sidebarVisible)) fail('desktop navigation state wrong');
        if (!phone && p !== '/404.html' && r.sidebarSide !== (isAr ? 'right' : 'left')) fail(`sidebar on ${r.sidebarSide}`);
        if (phone && r.photoCentered === false) fail('profile photo not centred');
        if (r.smallTargets) fail(`${r.smallTargets} touch targets smaller than 24px`);
        if (p !== '/404.html') {
          const expected = isAr ? p.replace(/^\/ar\//, '/') : '/ar' + p;
          if (r.langHref !== expected) fail(`language switch points to ${r.langHref}, expected ${expected}`);
        }
        if (errors.length) fail('JS errors: ' + errors.join('; '));
        summary[`${js ? 'JS' : 'noJS'} ${dev.name}`] = (summary[`${js ? 'JS' : 'noJS'} ${dev.name}`] || 0) + 1;
      }
      // Mobile menu opens (works with and without JS because it is a native <details> element)
      if (dev.width <= 760) {
        for (const p of ['/', '/ar/']) {
          await page.goto(BASE + p, { waitUntil: 'load' });
          await page.click('.mobile-menu summary');
          const n = await page.evaluate(() => [...document.querySelectorAll('.mobile-links a')].filter(a => a.getBoundingClientRect().height >= 40).length);
          checks++;
          if (n !== 13) failures.push(`${js ? 'JS' : 'noJS'} ${dev.name} ${p}: mobile menu shows ${n}/13 links`);
          if (SHOTS && js && (dev.name === 'iPhone-15')) await page.screenshot({ path: path.join(SHOTS, `${dev.name}${p === '/' ? '-en' : '-ar'}-menu.png`) });
        }
      }
      if (SHOTS && js) {
        for (const [p, n] of [['/', 'home-en'], ['/ar/', 'home-ar'], ['/publications/', 'pubs-en'], ['/ar/publications/', 'pubs-ar']]) {
          await page.goto(BASE + p, { waitUntil: 'load' });
          await page.screenshot({ path: path.join(SHOTS, `${dev.name}-${n}.png`), fullPage: false });
        }
      }
      await page.close();
    }
  }

  // Publications filter behaviour (JS on)
  const page = await browser.newPage();
  await page.goto(BASE + '/publications/', { waitUntil: 'load' });
  const total = await page.$$eval('#pub-list .publication', l => l.length);
  await page.type('#pub-filter-title', 'SCADA');
  const scada = await page.$$eval('#pub-list .publication', l => l.filter(x => !x.hidden).length);
  await page.evaluate(() => { const i = document.getElementById('pub-filter-title'); i.value = ''; i.dispatchEvent(new Event('input')); });
  await page.type('#pub-filter-venue', 'IEEE');
  const ieee = await page.$$eval('#pub-list .publication', l => l.filter(x => !x.hidden).length);
  await page.goto(BASE + '/publications/?area=ai-ml', { waitUntil: 'load' });
  const ai = await page.$$eval('#pub-list .publication', l => l.filter(x => !x.hidden).length);
  await page.select('#pub-sort', 'year-asc');
  const firstYear = await page.$eval('#pub-list .publication:not([hidden]) .pub-venue', el => el.textContent.slice(-4));
  checks += 4;
  console.log(`Publication filter: total=${total}, title~SCADA=${scada}, venue~IEEE=${ieee}, area=ai-ml=${ai}, oldest-first first year=${firstYear}`);
  const years = await page.$$eval('#pub-list .publication:not([hidden])', l => l.map(x => x.getAttribute('data-date')));
  const ascending = years.every((y, i) => i === 0 || years[i - 1] <= y);
  if (!(total > 0 && scada > 0 && scada < total && ieee > 0 && ieee < total && ai > 0 && ai < total && ascending)) failures.push('publication filters returned unexpected results');

  await browser.close();
  console.log(`Browser: ${exe}`);
  console.log(`Pages: ${paths.length}; device/JS combinations: ${Object.keys(summary).length}; checks: ${checks}`);
  if (failures.length) { console.log(`FAILURES (${failures.length}):`); failures.slice(0, 80).forEach(f => console.log(' - ' + f)); process.exit(1); }
  console.log('All browser checks passed.');
})().catch(err => { console.error(err); process.exit(1); });
