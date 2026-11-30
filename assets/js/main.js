/* Progressive enhancement only: every page is fully readable and navigable without JavaScript. */
(function () {
  'use strict';
  var doc = document;

  /* Copy-to-clipboard buttons (citation / BibTeX). */
  function copyText(text, done) {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else { fallback(); }
    function fallback() {
      var ta = doc.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      doc.body.appendChild(ta); ta.select();
      try { doc.execCommand('copy'); done(); } catch (e) { /* ignore */ }
      doc.body.removeChild(ta);
    }
  }
  doc.addEventListener('click', function (ev) {
    var btn = ev.target.closest ? ev.target.closest('[data-copy]') : null;
    if (!btn) return;
    var text = btn.getAttribute('data-copy');
    var target = btn.getAttribute('data-copy-target');
    if (target) { var el = doc.getElementById(target); if (el) text = el.textContent; }
    copyText(text, function () {
      var label = btn.getAttribute('data-copied') || 'Copied';
      var original = btn.textContent;
      btn.textContent = label;
      setTimeout(function () { btn.textContent = original; }, 1800);
    });
  });

  /* Publications: search, filter and sort. */
  var list = doc.getElementById('pub-list');
  if (!list) return;
  var items = Array.prototype.slice.call(list.querySelectorAll('.publication'));
  var fTitle = doc.getElementById('pub-filter-title');
  var fVenue = doc.getElementById('pub-filter-venue');
  var fArea = doc.getElementById('pub-filter-area');
  var fType = doc.getElementById('pub-filter-type');
  var fSort = doc.getElementById('pub-sort');
  var count = doc.getElementById('pub-count');
  var empty = doc.getElementById('pub-empty');

  var params = new URLSearchParams(location.search);
  if (params.get('area') && fArea) fArea.value = params.get('area');
  if (params.get('type') && fType) fType.value = params.get('type');
  if (params.get('q') && fTitle) fTitle.value = params.get('q');

  function norm(s) { return (s || '').toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, ''); }

  function apply() {
    var t = norm(fTitle && fTitle.value).trim();
    var v = norm(fVenue && fVenue.value).trim();
    var a = fArea ? fArea.value : '';
    var ty = fType ? fType.value : '';
    var shown = 0;
    items.forEach(function (li) {
      var ok = (!t || norm(li.getAttribute('data-title')).indexOf(t) !== -1) &&
               (!v || norm(li.getAttribute('data-venue')).indexOf(v) !== -1) &&
               (!a || (' ' + li.getAttribute('data-areas') + ' ').indexOf(' ' + a + ' ') !== -1) &&
               (!ty || li.getAttribute('data-type') === ty);
      li.hidden = !ok;
      if (ok) shown++;
    });
    var order = fSort ? fSort.value : 'year-desc';
    items.slice().sort(function (x, y) {
      var dx = x.getAttribute('data-date'), dy = y.getAttribute('data-date');
      if (order === 'year-asc') return dx < dy ? -1 : dx > dy ? 1 : 0;
      if (order === 'title') return x.getAttribute('data-title').localeCompare(y.getAttribute('data-title'));
      if (order === 'citations') return (+y.getAttribute('data-citations')) - (+x.getAttribute('data-citations'));
      return dx < dy ? 1 : dx > dy ? -1 : 0;
    }).forEach(function (li) { list.appendChild(li); });
    if (count) count.textContent = count.getAttribute('data-template').replace('{n}', shown).replace('{total}', items.length);
    if (empty) empty.hidden = shown !== 0;
  }
  [fTitle, fVenue].forEach(function (el) { if (el) el.addEventListener('input', apply); });
  [fArea, fType, fSort].forEach(function (el) { if (el) el.addEventListener('change', apply); });
  apply();
})();
