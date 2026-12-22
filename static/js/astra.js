/* ==========================================================================
   OpenLovePDF — Astra motion runtime
   Loads the Rust-compiled WebAssembly engine (static/wasm/astra_motion.wasm)
   and uses it to drive scroll reveals, parallax layers, 3D tilt, the scroll
   progress bar and the floating heart field. Falls back to equivalent JS math
   when WebAssembly is unavailable, so the page always works.
   ========================================================================== */
(function () {
  'use strict';

  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var WASM_URL = '/static/wasm/astra_motion.wasm';

  /* ----------------------------------------------------------- WASM bridge */
  var engine = null;

  function jsFallback() {
    function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
    return {
      ease_out_cubic: function (t) { t = clamp01(t); var i = 1 - t; return 1 - i * i * i; },
      reveal_progress: function (top, h, vh) {
        if (vh <= 0) return 1;
        var start = vh * 0.92, end = vh * 0.18, span = start - end;
        return span <= 0 ? 1 : clamp01((start - top) / span);
      },
      parallax_offset: function (cy, vh, speed) { return -(cy - vh * 0.5) * speed; },
      tilt_x: function (ny, max) { return (0.5 - clamp01(ny)) * max; },
      tilt_y: function (nx, max) { return (clamp01(nx) - 0.5) * max; },
      progress_ratio: function (sy, sh, vh) { var m = sh - vh; return m <= 0 ? 0 : clamp01(sy / m); },
      stagger: function (i, step, max) { return Math.min(Math.max(i, 0) * step, max); },
      heart_field: function (seed, count) {
        var out = [], s = seed || 0x9e3779b9;
        function rnd() { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return (s & 0xffffff) / 16777216; }
        for (var i = 0; i < count; i++) {
          out.push([rnd(), rnd(), 8 + rnd() * 26, 0.35 + rnd() * 0.85, rnd(), rnd() * 2 - 1, 0.10 + rnd() * 0.28]);
        }
        return out;
      },
      heart_y: function (y0, speed, phase, time) { var t = (time * speed + phase) % 1; return 1 - (t < 0 ? t + 1 : t); },
      heart_sway: function (drift, phase, time, amp) { return drift * Math.sin((time * 0.6 + phase) * 6.2831853) * amp; }
    };
  }

  function loadEngine() {
    if (!('WebAssembly' in window) || !window.fetch) return Promise.resolve(jsFallback());
    return fetch(WASM_URL)
      .then(function (r) { if (!r.ok) throw new Error('wasm ' + r.status); return r.arrayBuffer(); })
      .then(function (buf) { return WebAssembly.instantiate(buf, {}); })
      .then(function (result) {
        var ex = result.instance.exports;
        var mem = ex.memory;
        return {
          wasm: true,
          ease_out_cubic: ex.ease_out_cubic,
          reveal_progress: ex.reveal_progress,
          parallax_offset: ex.parallax_offset,
          tilt_x: ex.tilt_x,
          tilt_y: ex.tilt_y,
          progress_ratio: ex.progress_ratio,
          stagger: ex.stagger,
          heart_y: ex.heart_y,
          heart_sway: ex.heart_sway,
          heart_field: function (seed, count) {
            var n = ex.heart_field(seed, count, 1200, 900);
            var ptr = ex.heart_field_ptr();
            var arr = new Float32Array(mem.buffer, ptr, n * 7);
            var out = [];
            for (var i = 0; i < n; i++) {
              var b = i * 7;
              out.push([arr[b], arr[b + 1], arr[b + 2], arr[b + 3], arr[b + 4], arr[b + 5], arr[b + 6]]);
            }
            return out;
          }
        };
      })
      .catch(function () { return jsFallback(); });
  }

  /* ------------------------------------------------------ scroll progress */
  function initProgress() {
    var bar = document.createElement('div');
    bar.className = 'ax-progress';
    bar.setAttribute('aria-hidden', 'true');
    document.body.appendChild(bar);
    var ticking = false;
    function update() {
      ticking = false;
      var pct = engine.progress_ratio(window.scrollY, document.documentElement.scrollHeight, window.innerHeight);
      bar.style.width = (pct * 100).toFixed(2) + '%';
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(update); }
    }, { passive: true });
    window.addEventListener('resize', update);
    update();
  }

  /* ---------------------------------------------------------- scroll reveal */
  function initReveal() {
    var selector = [
      '.ax-hero__copy', '.ax-scene',
      '.ax-section__head', '.ax-section', '.category-block', '.tool-tile',
      '.modern-card', '.pricing-note__card', '.account-stat__item',
      '.ax-band', '.ax-band__card', '.ax-tool__head', '.ax-tool__card',
      '.ax-tool__related', '.page-head', '.chip-row',
      '.site-footer .footer-col', '.site-footer .footer-brand',
      '.ax-reveal'
    ].join(',');
    var nodes = Array.prototype.slice.call(document.querySelectorAll(selector));
    if (!nodes.length) return;

    nodes.forEach(function (el) {
      if (el.classList.contains('ax-reveal')) return;
      el.classList.add('ax-reveal');
    });

    document.querySelectorAll('.tool-grid, .pricing-note, .ax-band__grid').forEach(function (grid) {
      Array.prototype.forEach.call(grid.children, function (child, i) {
        if (child.classList.contains('ax-reveal')) {
          child.style.setProperty('--ax-delay', engine.stagger(i, 55, 440) + 'ms');
        }
      });
    });

    if (reduceMotion || !('IntersectionObserver' in window)) {
      nodes.forEach(function (el) { el.classList.add('ax-in'); });
      return;
    }

    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var el = entry.target;
        var rect = el.getBoundingClientRect();
        var p = engine.reveal_progress(rect.top, rect.height, window.innerHeight);
        el.style.transitionDuration = (0.35 + 0.45 * p).toFixed(2) + 's';
        el.classList.add('ax-in');
        io.unobserve(el);
      });
    }, { threshold: 0.06, rootMargin: '0px 0px -4% 0px' });

    nodes.forEach(function (el) { io.observe(el); });
  }

  /* -------------------------------------------------------------- parallax */
  function initParallax() {
    var layers = Array.prototype.slice.call(document.querySelectorAll('[data-ax-parallax]'));
    if (!layers.length || reduceMotion) return;
    var ticking = false;
    function update() {
      ticking = false;
      var vh = window.innerHeight;
      layers.forEach(function (layer) {
        var speed = parseFloat(layer.getAttribute('data-ax-parallax')) || 0.12;
        var rect = layer.getBoundingClientRect();
        var center = rect.top + rect.height / 2;
        var offset = engine.parallax_offset(center, vh, speed);
        layer.style.transform = 'translate3d(0,' + offset.toFixed(2) + 'px,0)';
      });
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(update); }
    }, { passive: true });
    window.addEventListener('resize', update);
    update();
  }

  /* ------------------------------------------------------------- 3D tilt */
  function initTilt() {
    if (reduceMotion) return;
    var nodes = Array.prototype.slice.call(document.querySelectorAll('.tool-tile, .ax-band__card, .pricing-note__card, .ax-scene__frame'));
    nodes.forEach(function (card) {
      card.classList.add('ax-tilt');
      var raf = null;
      var target = null;
      var isScene = card.classList.contains('ax-scene__frame');

      function apply() {
        raf = null;
        if (!target) return;
        var max = isScene ? 4 : 6;
        var rx = engine.tilt_x(target.y, max);
        var ry = engine.tilt_y(target.x, max);
        var base = isScene ? 'perspective(1400px) rotateY(-6deg) rotateX(2deg) ' : '';
        card.style.transform = base + 'perspective(900px) rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg) translateY(-4px)';
      }

      card.addEventListener('pointermove', function (e) {
        if (e.pointerType === 'touch') return;
        var rect = card.getBoundingClientRect();
        target = { x: (e.clientX - rect.left) / rect.width, y: (e.clientY - rect.top) / rect.height };
        if (!raf) raf = window.requestAnimationFrame(apply);
      });
      card.addEventListener('pointerleave', function () {
        target = null;
        card.style.transform = '';
      });
    });
  }

  /* ------------------------------------------------------- heart particle field */
  function initPetals() {
    if (reduceMotion) return;
    var hero = document.querySelector('.ax-hero');
    if (!hero) return;
    var count = window.innerWidth < 768 ? 8 : 18;
    var particles = engine.heart_field(0x0a57a, count);
    var nodes = [];
    particles.forEach(function (p) {
      var el = document.createElement('span');
      el.className = 'ax-petal';
      el.style.width = p[2].toFixed(1) + 'px';
      el.style.height = p[2].toFixed(1) + 'px';
      el.style.left = (p[0] * 100).toFixed(2) + '%';
      el.style.top = '0';
      hero.appendChild(el);
      nodes.push({ el: el, p: p });
    });

    var start = performance.now();
    var running = true;
    function frame(now) {
      if (!running) return;
      var t = (now - start) / 1000;
      var h = hero.clientHeight || 700;
      nodes.forEach(function (item) {
        var p = item.p;
        var y = engine.heart_y(p[1], p[3], p[4], t * 0.06);
        var x = engine.heart_sway(p[5], p[4], t * 0.25, 26);
        item.el.style.transform = 'translate3d(' + x.toFixed(1) + 'px,' + (y * h).toFixed(1) + 'px,0)';
        item.el.style.opacity = (p[6] * (0.35 + 0.65 * Math.sin(Math.PI * y))).toFixed(3);
      });
      window.requestAnimationFrame(frame);
    }
    window.requestAnimationFrame(frame);

    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) { running = entry.isIntersecting; if (running) window.requestAnimationFrame(frame); });
      }, { threshold: 0 }).observe(hero);
    }
  }

  /* ---------------------------------------------------------- header state */
  function initHeader() {
    var header = document.querySelector('.site-header');
    if (!header) return;
    var onScroll = function () { header.classList.toggle('ax-scrolled', window.scrollY > 10); };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  /* ------------------------------------------------------- back to top */
  function initBackToTop() {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'ax-totop';
    btn.setAttribute('aria-label', 'Back to top');
    btn.title = 'Back to top';
    btn.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5"/><path d="m5 12 7-7 7 7"/></svg>';
    document.body.appendChild(btn);
    var onScroll = function () {
      btn.classList.toggle('is-visible', window.scrollY > 420);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
    btn.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
      var main = document.getElementById('main');
      if (main) main.setAttribute('tabindex', '-1');
    });
  }

  /* ------------------------------------------------------ navbar search */
  function initSearch() {
    var input = document.getElementById('navToolSearch');
    var box = document.getElementById('navSearchResults');
    if (!input || !box) return;
    var url = input.getAttribute('data-search-url');
    var timer = null;
    var lastQuery = '';

    function close() {
      box.hidden = true;
      box.innerHTML = '';
      input.setAttribute('aria-expanded', 'false');
    }

    function render(results, q) {
      if (!results.length) {
        box.innerHTML = '<p class="nav-search__empty">No tool matches “' + q.replace(/[<>&]/g, '') + '”.</p>';
      } else {
        box.innerHTML = results.map(function (r) {
          return '<a class="nav-search__item" role="option" href="' + r.url + '">' +
            '<span class="nav-search__badge">' + r.badge + '</span>' +
            '<span class="nav-search__text"><strong>' + r.label + '</strong><small>' + r.description + '</small></span>' +
            '</a>';
        }).join('');
      }
      box.hidden = false;
      input.setAttribute('aria-expanded', 'true');
    }

    function search(q) {
      if (!q) { close(); return; }
      fetch(url + '?q=' + encodeURIComponent(q), { headers: { 'Accept': 'application/json' } })
        .then(function (r) { return r.json(); })
        .then(function (data) { if (q === lastQuery) render(data.results || [], q); })
        .catch(function () { close(); });
    }

    input.addEventListener('input', function () {
      var q = input.value.trim();
      lastQuery = q;
      clearTimeout(timer);
      timer = setTimeout(function () { search(q); }, 120);
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { close(); input.blur(); }
      if (e.key === 'Enter') {
        var first = box.querySelector('a');
        if (first) { e.preventDefault(); window.location.href = first.getAttribute('href'); }
      }
    });
    document.addEventListener('click', function (e) {
      if (!e.target.closest('.nav-search')) close();
    });
  }

  function boot() {
    initProgress();
    initReveal();
    initParallax();
    initTilt();
    initPetals();
    initHeader();
    initBackToTop();
    initSearch();
  }

  loadEngine().then(function (ex) {
    engine = ex;
    window.OPENLOVEPDF_ASTRA = { wasm: !!ex.wasm };
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', boot);
    } else {
      boot();
    }
  });
})();
