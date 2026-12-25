/* نصيحة تك — صفحة تصميم المواقع | كل حاجة بـ JS بسيط، من غير أي مكتبة */
(function () {
  'use strict';

  var revealAll = function () {
    var all = document.querySelectorAll('.rv');
    for (var i = 0; i < all.length; i++) all[i].classList.add('in');
  };

  try {
    /* ---------------- opening ---------------- */
    var intro = document.getElementById('intro');
    var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (intro && document.documentElement.classList.contains('has-intro') && !reduce) {
      var g = document.getElementById('ticks');
      var N = 60;
      if (g) {
        var svgNS = 'http://www.w3.org/2000/svg';
        for (var i = 0; i < N; i++) {
          var a = (i / N) * Math.PI * 2 - Math.PI / 2;
          var r1 = i % 5 === 0 ? 56 : 59, r2 = 65;
          var ln = document.createElementNS(svgNS, 'line');
          ln.setAttribute('x1', (70 + Math.cos(a) * r1).toFixed(2));
          ln.setAttribute('y1', (70 + Math.sin(a) * r1).toFixed(2));
          ln.setAttribute('x2', (70 + Math.cos(a) * r2).toFixed(2));
          ln.setAttribute('y2', (70 + Math.sin(a) * r2).toFixed(2));
          g.appendChild(ln);
        }
      }
      var ticks = g ? g.childNodes : [];
      var numEl = document.getElementById('introNum');
      var title = intro.querySelector('.intro-title');
      var sub = intro.querySelector('.intro-sub');
      var skipBtn = document.getElementById('introSkip');
      var lifted = false;
      var t0 = Date.now();

      var lift = function () {
        if (lifted) return;
        lifted = true;
        intro.classList.add('lift');
        document.documentElement.classList.remove('has-intro');
        try { sessionStorage.setItem('nj_design_intro', '1'); } catch (e) {}
        window.setTimeout(function () { if (intro.parentNode) intro.parentNode.removeChild(intro); }, 800);
      };

      var tick = function () {
        if (lifted) return;
        var p = Math.min(1, (Date.now() - t0) / 900);
        var eased = 1 - Math.pow(1 - p, 3);
        if (numEl) numEl.textContent = Math.round(eased * 100);
        for (var k = 0; k < ticks.length; k++) {
          if (ticks[k].classList) ticks[k].classList.toggle('on', k < eased * N);
        }
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);

      window.setTimeout(function () { if (title) title.classList.add('on'); }, 980);
      window.setTimeout(function () { if (sub) sub.classList.add('on'); }, 1120);
      window.setTimeout(lift, 1900);

      if (skipBtn) skipBtn.addEventListener('click', lift);
      intro.addEventListener('click', function (e) { if (e.target === intro) lift(); });
      window.addEventListener('keydown', lift, { once: true });
      window.addEventListener('wheel', lift, { once: true, passive: true });
      window.addEventListener('touchstart', lift, { once: true, passive: true });
    } else if (intro && intro.parentNode) {
      intro.parentNode.removeChild(intro);
      document.documentElement.classList.remove('has-intro');
    }

    /* ---------------- sample switcher ---------------- */
    var SAMPLES = {
      warsha: {
        desk: 'img/sample-desktop.webp', mob: 'img/sample-mobile.webp',
        url: 'nasihat-tech.pages.dev/warsha',
        deskAlt: 'موقع ورشة موبايل على الكمبيوتر: عنوان كبير، أربع عروض بأسعارها، وشريط مواصفات',
        mobAlt: 'نفس موقع الورشة على شاشة الموبايل'
      },
      phones: {
        desk: 'img/sample-phones-desktop.webp', mob: 'img/sample-phones-mobile.webp',
        url: 'nasihat-tech.pages.dev',
        deskAlt: 'موقع أسعار الموبايلات على الكمبيوتر: واجهة غامقة، بحث، وكروت موبايلات بأسعارها',
        mobAlt: 'موقع أسعار الموبايلات على شاشة الموبايل'
      }
    };
    var devices = document.getElementById('devices');
    if (devices) {
      var tabs = devices.querySelectorAll('.dev-tab');
      var deskImg = devices.querySelector('[data-desk]');
      var mobImg = devices.querySelector('[data-mob]');
      var urlEl = devices.querySelector('[data-url]');
      var swapTo = function (key) {
        var s = SAMPLES[key];
        if (!s) return;
        devices.classList.add('swapping');
        window.setTimeout(function () {
          if (deskImg) { deskImg.src = s.desk; deskImg.alt = s.deskAlt; }
          if (mobImg) { mobImg.src = s.mob; mobImg.alt = s.mobAlt; }
          if (urlEl) urlEl.textContent = s.url;
          devices.classList.remove('swapping');
        }, 190);
      };
      for (var t = 0; t < tabs.length; t++) {
        tabs[t].addEventListener('click', function () {
          for (var j = 0; j < tabs.length; j++) {
            tabs[j].classList.toggle('on', tabs[j] === this);
            tabs[j].setAttribute('aria-selected', tabs[j] === this ? 'true' : 'false');
          }
          swapTo(this.getAttribute('data-sample'));
        });
      }
    }

    /* ---------------- before / after ---------------- */
    var cmp = document.getElementById('cmp');
    if (cmp) {
      var stage = cmp.querySelector('.cmp-stage');
      var handle = document.getElementById('cmpHandle');
      var dragging = false;
      var setX = function (pct) {
        pct = Math.max(2, Math.min(98, pct));
        stage.style.setProperty('--x', pct.toFixed(2) + '%');
        if (handle) {
          handle.setAttribute('aria-valuenow', Math.round(pct));
          handle.setAttribute('aria-valuetext', Math.round(pct) + '% من الصفحة الخام');
        }
      };
      var fromEvent = function (e) {
        var r = stage.getBoundingClientRect();
        setX(((e.clientX - r.left) / r.width) * 100);
      };
      stage.addEventListener('pointerdown', function (e) {
        dragging = true;
        try { stage.setPointerCapture(e.pointerId); } catch (err) {}
        fromEvent(e);
      });
      stage.addEventListener('pointermove', function (e) { if (dragging) fromEvent(e); });
      var stop = function () { dragging = false; };
      stage.addEventListener('pointerup', stop);
      stage.addEventListener('pointercancel', stop);
      stage.addEventListener('pointerleave', function () { if (dragging) return; });
      if (handle) {
        handle.addEventListener('keydown', function (e) {
          var cur = parseFloat(handle.getAttribute('aria-valuenow')) || 46;
          if (e.key === 'ArrowLeft') { setX(cur - 4); e.preventDefault(); }
          else if (e.key === 'ArrowRight') { setX(cur + 4); e.preventDefault(); }
          else if (e.key === 'Home') { setX(2); e.preventDefault(); }
          else if (e.key === 'End') { setX(98); e.preventDefault(); }
        });
      }
    }

    /* ---------------- builder ---------------- */
    var PRESETS = {
      workshop: {
        name: 'ورشة النور', kick: 'صيانة موبايل',
        head: 'شاشتك اتكسرت؟ نصّلحها في نفس اليوم.',
        sub: 'شاشة، بطارية، سوفتوير — وقطع بضمان.',
        svc: ['تغيير شاشة', 'تغيير بطارية', 'سوفتوير وفورمات'],
        price: '250 جنيه'
      },
      shop: {
        name: 'موبايل شوب', kick: 'بيع موبايلات',
        head: 'موبايل جديد أو مستعمل، بسعر مكتوب.',
        sub: 'أجهزة مضمونة، فاتورة، وتقسيط لو محتاج.',
        svc: ['موبايلات جديدة', 'مستعمل مضمون', 'إكسسوارات'],
        price: '4,500 جنيه'
      },
      center: {
        name: 'تكنو فيكس', kick: 'صيانة أجهزة',
        head: 'لابتوب وتابل، بنصلحه وبنرجّعه.',
        sub: 'صيانة، تنظيف، واسترجاع بيانات.',
        svc: ['صيانة لابتوب', 'تنظيف وتبريد', 'استرجاع بيانات'],
        price: '300 جنيه'
      }
    };
    var bphone = document.getElementById('bphone');
    if (bphone) {
      var q = function (sel) { return bphone.querySelector(sel); };
      var setType = function (key) {
        var p = PRESETS[key];
        if (!p) return;
        var map = { '[data-name]': p.name, '[data-kick]': p.kick, '[data-head]': p.head, '[data-sub]': p.sub, '[data-price]': p.price };
        Object.keys(map).forEach(function (sel) { var el = q(sel); if (el) el.textContent = map[sel]; });
        var items = bphone.querySelectorAll('[data-svc]');
        for (var i = 0; i < items.length; i++) if (p.svc[i]) items[i].textContent = p.svc[i];
        var head = q('[data-head]');
        if (head) { head.style.animation = 'none'; void head.offsetWidth; head.style.animation = 'land .4s cubic-bezier(.2,.8,.3,1) both'; }
      };

      var typeBtns = document.querySelectorAll('.bchip');
      for (var b = 0; b < typeBtns.length; b++) {
        typeBtns[b].addEventListener('click', function () {
          for (var j = 0; j < typeBtns.length; j++) {
            typeBtns[j].classList.toggle('on', typeBtns[j] === this);
            typeBtns[j].setAttribute('aria-pressed', typeBtns[j] === this ? 'true' : 'false');
          }
          setType(this.getAttribute('data-type'));
        });
      }

      var sws = document.querySelectorAll('.sw');
      for (var s = 0; s < sws.length; s++) {
        sws[s].addEventListener('click', function () {
          for (var j = 0; j < sws.length; j++) {
            sws[j].classList.toggle('on', sws[j] === this);
            sws[j].setAttribute('aria-pressed', sws[j] === this ? 'true' : 'false');
          }
          bphone.style.setProperty('--acc', this.getAttribute('data-accent'));
        });
      }

      var modeBtns = document.querySelectorAll('.seg button');
      for (var m = 0; m < modeBtns.length; m++) {
        modeBtns[m].addEventListener('click', function () {
          for (var j = 0; j < modeBtns.length; j++) {
            modeBtns[j].classList.toggle('on', modeBtns[j] === this);
            modeBtns[j].setAttribute('aria-pressed', modeBtns[j] === this ? 'true' : 'false');
          }
          bphone.setAttribute('data-mode', this.getAttribute('data-mode'));
        });
      }

      var toggles = bphone ? document.querySelectorAll('.switches input') : [];
      for (var k = 0; k < toggles.length; k++) {
        toggles[k].addEventListener('change', function () {
          var block = bphone.querySelector('[data-block="' + this.getAttribute('data-sec') + '"]');
          if (!block) return;
          if (this.checked) {
            block.hidden = false;
            block.classList.remove('land');
            void block.offsetWidth;
            block.classList.add('land');
          } else {
            block.hidden = true;
          }
        });
      }
    }

    /* ---------------- build mock: steps ---------------- */
    var mock = document.getElementById('mock');
    var stepsWrap = document.getElementById('buildSteps');
    if (mock && stepsWrap) {
      var steps = stepsWrap.querySelectorAll('li');
      var cap = document.getElementById('mockCap');
      var CAPS = ['كلام ومحتوى بس', 'اتقسم على أقسام', 'الشكل واللون', 'المقاسات والتفاصيل', 'بقى شغال على النت'];
      var current = 0;
      var setStep = function (n) {
        if (n === current) return;
        current = n;
        mock.setAttribute('data-step', n);
        for (var i = 0; i < steps.length; i++) {
          steps[i].classList.toggle('on', parseInt(steps[i].getAttribute('data-step'), 10) === n);
        }
        if (cap) cap.textContent = CAPS[n - 1] || CAPS[0];
      };
      setStep(1);
      for (var si = 0; si < steps.length; si++) {
        steps[si].classList.toggle('on', si === 0);
      }

      if ('IntersectionObserver' in window && !window.matchMedia('(max-width:699px)').matches) {
        var io = new IntersectionObserver(function (entries) {
          entries.forEach(function (en) {
            if (en.isIntersecting) setStep(parseInt(en.target.getAttribute('data-step'), 10));
          });
        }, { rootMargin: '-45% 0px -45% 0px', threshold: 0 });
        for (var ii = 0; ii < steps.length; ii++) io.observe(steps[ii]);
      } else if ('IntersectionObserver' in window) {
        /* small screens: the mock is not sticky, so it plays itself while it is on screen */
        var timer = null;
        var step = 1;
        var auto = new IntersectionObserver(function (entries) {
          entries.forEach(function (en) {
            if (en.isIntersecting && !timer) {
              timer = window.setInterval(function () {
                step = step >= 5 ? 1 : step + 1;
                setStep(step);
              }, 1500);
            } else if (!en.isIntersecting && timer) {
              window.clearInterval(timer); timer = null;
            }
          });
        }, { threshold: 0.35 });
        auto.observe(mock);
      }
    }

    /* ---------------- reveal on scroll ---------------- */
    var rvs = document.querySelectorAll('.rv');
    if ('IntersectionObserver' in window) {
      var groups = new Map();
      var ro = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (!en.isIntersecting) return;
          var el = en.target;
          var parent = el.parentNode;
          var idx = groups.get(parent) ? groups.get(parent).indexOf(el) : 0;
          el.style.transitionDelay = Math.min(idx, 5) * 70 + 'ms';
          el.classList.add('in');
          ro.unobserve(el);
        });
      }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
      for (var r = 0; r < rvs.length; r++) {
        var p = rvs[r].parentNode;
        if (!groups.has(p)) groups.set(p, []);
        groups.get(p).push(rvs[r]);
        ro.observe(rvs[r]);
      }
      /* anything already on screen at load, and a safety net if the observer misses */
      window.setTimeout(function () {
        for (var i = 0; i < rvs.length; i++) {
          var rect = rvs[i].getBoundingClientRect();
          if (rect.top < window.innerHeight * 0.95) rvs[i].classList.add('in');
        }
      }, 600);
    } else {
      revealAll();
    }
  } catch (err) {
    revealAll();
  }
})();
