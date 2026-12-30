/* ورشة موبايل — الرف، الباكات، ولوحة الباك.
   كل حاجة بتتقرا من الـ DOM: أي باك جديد بيتضاف كـ <article class="pack"> جوه <div class="fam">
   بيظهر لوحده في الرف والعدادات ولوحة الباك، من غير أي تعديل تاني. */
(function () {
  'use strict';
  var root = document.documentElement;
  root.classList.add('js');

  var fams = [].slice.call(document.querySelectorAll('.fam'));
  var chipsBox = document.querySelector('.fams');
  var select = document.getElementById('famsel');
  var packs = [].slice.call(document.querySelectorAll('.fam .pack'));

  function casesOf(p) { return p.querySelectorAll('.citem').length; }
  function famName(g) { var h = g.querySelector('.famh h3'); return h ? h.textContent.trim() : ''; }
  function packCount(g) { return g.querySelectorAll('.pack').length; }
  function casesCount(g) {
    var n = 0; [].forEach.call(g.querySelectorAll('.pack'), function (p) { n += casesOf(p); }); return n;
  }
  function arabicCount(n, one, two, many) {
    if (n === 1) return one; if (n === 2) return two; return many;
  }

  /* ---------- counters ---------- */
  var totalPacks = packs.length;
  var totalCases = packs.reduce(function (a, p) { return a + casesOf(p); }, 0);
  function fill(sel, val) {
    [].forEach.call(document.querySelectorAll(sel), function (el) { el.textContent = val; });
  }
  fill('[data-count="packs"]', totalPacks);
  fill('[data-count="cases"]', totalCases);
  fill('[data-count="fams"]', fams.length);

  /* the hero dossier shows the first pack on the shelf, so it can never drift */
  var obj = document.querySelector('.packobj');
  if (obj && packs[0]) {
    var p0 = packs[0];
    var on = obj.querySelector('.no'), oh = obj.querySelector('h3'), ot = obj.querySelector('.tab');
    var p0pk = p0.querySelector('.pk'), p0h = p0.querySelector('h3'), p0n = p0.querySelectorAll('.citem').length;
    if (on && p0pk) on.textContent = p0pk.textContent.trim();
    if (oh && p0h) oh.textContent = p0h.textContent.trim();
    if (ot && p0n) ot.textContent = p0n + ' ' + arabicCount(p0n, 'حالة', 'حالتين', 'حالات');
  }

  /* ---------- family rail + select, built from the groups ---------- */
  function buildRail() {
    if (!chipsBox) return;
    var html = '<button class="fam-chip on" data-f="all" type="button">الكل <b>' + totalPacks + '</b></button>';
    fams.forEach(function (g) {
      var f = g.getAttribute('data-fam') || '';
      html += '<button class="fam-chip" data-f="' + f + '" type="button">' + famName(g) + ' <b>' + packCount(g) + '</b></button>';
    });
    chipsBox.innerHTML = html;
    if (select) {
      var opts = '<option value="all">كل الباكات (' + totalPacks + ')</option>';
      fams.forEach(function (g) {
        opts += '<option value="' + (g.getAttribute('data-fam') || '') + '">' + famName(g) + ' (' + packCount(g) + ')</option>';
      });
      select.innerHTML = opts;
    }
  }
  buildRail();

  fams.forEach(function (g) {
    var s = g.querySelector('.famh span');
    if (s) s.textContent = packCount(g) + ' ' + arabicCount(packCount(g), 'باك', 'باكات', 'باكات') + ' · ' + casesCount(g) + ' حالة';
  });

  /* ---------- filter ---------- */
  function applyFilter(f) {
    [].forEach.call(document.querySelectorAll('.fam-chip'), function (x) {
      x.classList.toggle('on', x.getAttribute('data-f') === f);
    });
    fams.forEach(function (g) { g.hidden = !(f === 'all' || g.getAttribute('data-fam') === f); });
    if (select && select.value !== f) select.value = f;
  }
  if (chipsBox) {
    chipsBox.addEventListener('click', function (e) {
      var b = e.target.closest('.fam-chip'); if (!b) return;
      applyFilter(b.getAttribute('data-f'));
    });
  }
  if (select) select.addEventListener('change', function () { applyFilter(select.value); });

  /* fade cue on the rail's overflowing edge, only when it really overflows */
  function railFade() {
    if (!chipsBox) return;
    var max = chipsBox.scrollWidth - chipsBox.clientWidth;
    var x = Math.abs(chipsBox.scrollLeft);
    var canNext = max > 2 && x < max - 2, canPrev = max > 2 && x > 2;
    chipsBox.classList.toggle('fade-l', canNext);
    chipsBox.classList.toggle('fade-r', canPrev);
    if (navNext) navNext.hidden = !canNext;
    if (navPrev) navPrev.hidden = !canPrev;
  }
  /* arrows for mouse users: the rail hides its scrollbar, so give it a handle */
  var navNext = null, navPrev = null;
  if (chipsBox && chipsBox.parentNode) {
    var nav = document.createElement('div');
    nav.className = 'railnav';
    nav.innerHTML = '<button class="rn" data-dir="-1" type="button" aria-label="عائلات تانية">' +
        '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M10 3L5 8l5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg></button>' +
      '<button class="rn" data-dir="1" type="button" aria-label="العائلات اللي قبلها">' +
        '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M6 3l5 5-5 5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg></button>';
    chipsBox.parentNode.insertBefore(nav, chipsBox);
    navNext = nav.children[0];
    navPrev = nav.children[1];
    nav.addEventListener('click', function (e) {
      var b = e.target.closest('.rn');
      if (!b || !chipsBox) return;
      chipsBox.scrollBy({ left: (+b.getAttribute('data-dir')) * Math.round(chipsBox.clientWidth * 0.7), behavior: 'smooth' });
    });
  }

  railFade();
  if (chipsBox) chipsBox.addEventListener('scroll', railFade, { passive: true });
  window.addEventListener('resize', railFade);
  window.addEventListener('load', railFade);

  /* ---------- open button on every dossier ---------- */
  var OPEN_SVG = '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M2 4.5h12M2 8h12M2 11.5h7" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>';
  packs.forEach(function (p, i) {
    var buy = p.querySelector('.pack-buy');
    if (!buy || buy.querySelector('.pk-open')) return;
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'pk-open';
    b.setAttribute('aria-label', 'افتح تفاصيل ' + (p.querySelector('h3') ? p.querySelector('h3').textContent.trim() : 'الباك'));
    b.innerHTML = OPEN_SVG + '<span>الحالات</span>';
    b.addEventListener('click', function () { openInspector(p); });
    buy.appendChild(b);
    /* the whole card is clickable except the order button */
    p.addEventListener('click', function (e) {
      if (e.target.closest('a')) return;
      openInspector(p);
    });
    p.style.setProperty('--i', i % 6);
  });

  /* ---------- every order label stays on one line ---------- */
  /* لو العنوان طويل على الزرار، الزرار بيقصر نفسه لـ «اطلب باك 01» بدل ما ينزل تلات سطور. */
  function fitLabel(a, shortText) {
    var span = a.querySelector('span.bl');
    if (!span) {
      var node = null;
      [].forEach.call(a.childNodes, function (n) { if (n.nodeType === 3 && n.textContent.trim()) node = n; });
      var text = (node ? node.textContent : a.textContent).trim();
      a.setAttribute('data-label', text);
      if (!a.getAttribute('aria-label')) a.setAttribute('aria-label', text);
      if (!a.getAttribute('title')) a.setAttribute('title', text);
      span = document.createElement('span');
      span.className = 'bl';
      span.textContent = text;
      if (node) a.replaceChild(span, node); else a.insertBefore(span, a.firstChild);
    }
    var full = a.getAttribute('data-label') || span.textContent;
    span.textContent = full;
    if (shortText && span.scrollWidth > span.clientWidth + 1) span.textContent = shortText;
  }
  function fitOrderLabels() {
    packs.forEach(function (p) {
      var a = p.querySelector('.pack-buy a.btn');
      if (!a) return;
      var num = p.querySelector('.pk');
      var m = num ? num.textContent.match(/\d+/) : null;
      fitLabel(a, m ? 'اطلب باك ' + m[0] : '');
    });
  }
  fitOrderLabels();
  var fitT;
  window.addEventListener('resize', function () { clearTimeout(fitT); fitT = setTimeout(fitOrderLabels, 120); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitOrderLabels);

  /* ---------- inspector ---------- */
  var insp = document.getElementById('insp');
  var inspBody = insp ? insp.querySelector('.insp-body') : null;
  var lastFocus = null;

  function famOf(p) {
    var g = p.closest('.fam'); return g ? famName(g) : '';
  }
  function esc(s) { return String(s == null ? '' : s); }

  function openInspector(p) {
    if (!insp) return;
    lastFocus = document.activeElement;
    var num = p.querySelector('.pk') ? p.querySelector('.pk').textContent.trim() : '';
    var title = p.querySelector('h3') ? p.querySelector('h3').textContent.trim() : '';
    var desc = p.querySelector('.pd') ? p.querySelector('.pd').textContent.trim() : '';
    var meta = '';
    var pm = p.querySelector('.pm');
    if (pm) { [].forEach.call(pm.children, function (c) { meta += '<span>' + c.innerHTML + '</span>'; }); }
    var buyLink = p.querySelector('.pack-buy a.btn');
    var amountEl = p.querySelector('.pack-buy .amount');
    var items = p.querySelectorAll('.citem');
    var cases = '';
    [].forEach.call(items, function (it) {
      var cn = it.querySelector('.cn'), ct = it.querySelector('.ct'), cd = it.querySelector('.cd');
      cases += '<div class="ic"><span class="cn">' + esc(cn && cn.textContent) + '</span><div>' +
        '<div class="ct">' + esc(ct && ct.textContent) + '</div>' +
        '<div class="cd">' + esc(cd && cd.textContent) + '</div></div></div>';
    });
    insp.querySelector('.fam-tag').textContent = famOf(p);
    inspBody.innerHTML =
      '<div class="pk">' + num + '</div>' +
      '<h3>' + title + '</h3>' +
      '<p class="pd">' + desc + '</p>' +
      '<div class="pm">' + meta + '</div>' +
      '<div class="insp-cases"><h4><span>' + items.length + ' حالة</span><span>دوس على حالة تشوف سطرها</span></h4>' + cases + '</div>' +
      '<div class="insp-buy">' + (amountEl ? '<span class="amount">' + amountEl.innerHTML + '</span>' : '') +
      (buyLink ? '<a class="btn" href="' + buyLink.getAttribute('href') + '" target="_blank" rel="noopener"><span class="bl">' + esc(buyLink.getAttribute('data-label') || buyLink.textContent.trim()) + '</span>' +
        '<svg class="ar" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M13 8H3M7 4L3 8l4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></a>' : '') +
      '</div>';
    [].forEach.call(inspBody.querySelectorAll('.ic'), function (ic) {
      ic.addEventListener('click', function () { ic.classList.toggle('open'); });
    });
    insp.classList.add('on');
    document.body.classList.add('lock');
    inspBody.scrollTop = 0;
    var closeBtn = insp.querySelector('.insp-close');
    if (closeBtn) closeBtn.focus();
  }

  function closeInspector() {
    if (!insp || !insp.classList.contains('on')) return;
    insp.classList.remove('on');
    document.body.classList.remove('lock');
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  if (insp) {
    insp.addEventListener('click', function (e) {
      if (e.target.closest('.insp-close') || e.target.classList.contains('bd')) closeInspector();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeInspector();
    });
  }

  /* ---------- the three pages of a case ---------- */
  var tabs = [].slice.call(document.querySelectorAll('.ptab'));
  var panes = [].slice.call(document.querySelectorAll('.ppane'));
  function showPage(i) {
    tabs.forEach(function (t, k) { t.classList.toggle('on', k === i); t.setAttribute('aria-selected', k === i ? 'true' : 'false'); });
    panes.forEach(function (p, k) { p.classList.toggle('on', k === i); });
  }
  tabs.forEach(function (t, i) { t.addEventListener('click', function () { showPage(i); }); });
  if (tabs.length) showPage(0);

  /* ---------- sticky rail shadow ---------- */
  if (chipsBox) {
    var railWrap = chipsBox.parentNode && chipsBox.parentNode.classList &&
      chipsBox.parentNode.classList.contains('railwrap') ? chipsBox.parentNode : null;
    var stickEl = railWrap || chipsBox;
    var onScroll = function () {
      var stickTop = parseFloat(getComputedStyle(stickEl).top) || 0;
      var stuck = stickEl.getBoundingClientRect().top <= stickTop + 1;
      chipsBox.classList.toggle('stuck', stuck);
      if (railWrap) railWrap.classList.toggle('stuck', stuck);
      document.body.classList.toggle('rail-stuck', stuck);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  /* ---------- reveals ---------- */
  var targets = [].slice.call(document.querySelectorAll('.pack, .famh, .shead, .inside, .hstats, .packobj'));
  if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) {
    targets.forEach(function (t) { t.classList.add('in'); });
  } else {
    targets.forEach(function (t) { t.classList.add('rv'); });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    targets.forEach(function (t) { io.observe(t); });
    setTimeout(function () { targets.forEach(function (t) { t.classList.add('in'); }); }, 2500);
  }
  /* ---------- marquee: أسماء العائلات تحت الهيرو ---------- */
  (function marquee() {
    var hero = document.querySelector('.hero');
    if (!hero) return;
    var items = fams.map(function (g) {
      var h = g.querySelector('.famh h3');
      return h ? { n: h.textContent.trim(), c: g.querySelectorAll('.pack').length } : null;
    }).filter(Boolean);
    if (!items.length) return;
    var strip = document.createElement('div');
    strip.className = 'marq';
    strip.setAttribute('aria-hidden', 'true');
    var track = document.createElement('div');
    track.className = 'marq-t';
    var one = items.map(function (x) { return '<i>' + x.n + ' <b>' + x.c + '</b></i>'; }).join('');
    track.innerHTML = one + one;
    strip.appendChild(track);
    var wrap = hero.closest('.wrap') || hero;
    wrap.parentNode.insertBefore(strip, wrap.nextSibling);
  })();

  /* ---------- خط التقدم فوق ---------- */
  (function progress() {
    var bar = document.createElement('div'), fill = document.createElement('i');
    bar.className = 'prog'; bar.appendChild(fill);
    document.body.appendChild(bar);
    var queued = false;
    function upd() {
      queued = false;
      var h = document.documentElement.scrollHeight - window.innerHeight;
      var v = h > 0 ? Math.min(1, Math.max(0, window.scrollY / h)) : 0;
      fill.style.setProperty('--p', v.toFixed(4));
    }
    window.addEventListener('scroll', function () {
      if (!queued) { queued = true; requestAnimationFrame(upd); }
    }, { passive: true });
    window.addEventListener('resize', upd);
    upd();
  })();

  /* ---------- الكارت بيتوهج تحت الصباع / الماوس ---------- */
  var fine = window.matchMedia && window.matchMedia('(hover:hover) and (pointer:fine)').matches;
  packs.forEach(function (p) {
    if (fine) {
      p.addEventListener('pointermove', function (e) {
        var r = p.getBoundingClientRect();
        p.style.setProperty('--mx', ((e.clientX - r.left) / r.width * 100).toFixed(1) + '%');
        p.style.setProperty('--my', ((e.clientY - r.top) / r.height * 100).toFixed(1) + '%');
      }, { passive: true });
    }
    p.addEventListener('pointerdown', function () {
      p.classList.add('lit');
      clearTimeout(p._litT);
      p._litT = setTimeout(function () { p.classList.remove('lit'); }, 700);
    }, { passive: true });
  });


  /* ---------- كل الباكات ظاهرة افتراضيًا (قرار 30 ديسمبر): مفيش حد للعرض ---------- */
  var LIMIT = Infinity, showBtn = document.getElementById('showall'), limited = false;
  function applyLimit() {
    packs.forEach(function (p, i) { p.classList.toggle('is-hidden', limited && i >= LIMIT); });
    if (showBtn) showBtn.hidden = !limited;
  }
  if (showBtn) showBtn.addEventListener('click', function () { limited = false; applyLimit(); });
  /* اختيار عائلة بيلغي التحديد، عشان الفلتر ما يطلعش فاضي */
  if (chipsBox) chipsBox.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('.fam-chip')) { limited = false; applyLimit(); }
  });
  if (select) select.addEventListener('change', function () { limited = false; applyLimit(); });
  applyLimit();

})();
