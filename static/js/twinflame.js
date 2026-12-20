/* ==========================================================================
   OpenLovePDF — Twin-Flame Love theme interactions
   Scroll progress heart, scroll reveals, parallax layers, 3D tilt cards,
   floating hearts in the hero, and header state. No dependencies.
   ========================================================================== */
(function () {
  'use strict';

  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var root = document.documentElement;

  /* ------------------------------------------------------ scroll progress */
  function initProgress() {
    var bar = document.createElement('div');
    bar.className = 'tf-progress';
    bar.setAttribute('aria-hidden', 'true');
    document.body.appendChild(bar);
    var ticking = false;
    function update() {
      ticking = false;
      var max = document.documentElement.scrollHeight - window.innerHeight;
      var pct = max > 0 ? Math.min(100, Math.max(0, (window.scrollY / max) * 100)) : 0;
      bar.style.width = pct + '%';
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
      '.hero .hero__inner > *',
      '.tf-hero__copy', '.tf-scene',
      '.section-head', '.category-block', '.tool-tile',
      '.modern-card', '.pricing-note__card', '.account-stat__item',
      '.tf-twin', '.tf-twin__card', '.tf-tool__head', '.tf-tool__card',
      '.tf-tool__related', '.page-head', '.chip-row',
      '.site-footer .footer-col', '.site-footer .footer-brand',
      '.tf-reveal'
    ].join(',');

    var nodes = Array.prototype.slice.call(document.querySelectorAll(selector));
    if (!nodes.length) return;

    nodes.forEach(function (el) {
      if (el.classList.contains('tf-reveal')) return;
      el.classList.add('tf-reveal');
    });

    // Stagger siblings in grids so cards cascade in.
    document.querySelectorAll('.tool-grid, .pricing-note, .tf-twin__grid').forEach(function (grid) {
      Array.prototype.forEach.call(grid.children, function (child, i) {
        if (child.classList.contains('tf-reveal')) {
          child.style.setProperty('--tf-delay', Math.min(i * 55, 440) + 'ms');
        }
      });
    });

    if (reduceMotion || !('IntersectionObserver' in window)) {
      nodes.forEach(function (el) { el.classList.add('tf-in'); });
      return;
    }

    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('tf-in');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -6% 0px' });

    nodes.forEach(function (el) { io.observe(el); });
  }

  /* -------------------------------------------------------------- parallax */
  function initParallax() {
    var layers = Array.prototype.slice.call(document.querySelectorAll('[data-tf-parallax]'));
    if (!layers.length || reduceMotion) return;
    var ticking = false;
    function update() {
      ticking = false;
      var vh = window.innerHeight;
      layers.forEach(function (layer) {
        var speed = parseFloat(layer.getAttribute('data-tf-parallax')) || 0.15;
        var rect = layer.getBoundingClientRect();
        var center = rect.top + rect.height / 2 - vh / 2;
        var offset = -center * speed;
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
    var selector = '.tool-tile, .tf-twin__card, .pricing-note__card, .tf-scene__frame';
    var nodes = Array.prototype.slice.call(document.querySelectorAll(selector));
    if (!nodes.length) return;

    nodes.forEach(function (card) {
      if (card.dataset.tfTilt === 'off') return;
      card.classList.add('tf-tilt');
      var raf = null;
      var target = null;

      function apply() {
        raf = null;
        if (!target) return;
        var max = card.classList.contains('tf-scene__frame') ? 4 : 7;
        var rx = (0.5 - target.y) * max;
        var ry = (target.x - 0.5) * max;
        var base = card.classList.contains('tf-scene__frame')
          ? 'perspective(1400px) rotateY(-7deg) rotateX(3deg) '
          : '';
        card.style.transform = base + 'perspective(900px) rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg) translateY(-5px)';
      }

      card.addEventListener('pointermove', function (e) {
        if (e.pointerType === 'touch') return;
        var rect = card.getBoundingClientRect();
        target = { x: (e.clientX - rect.left) / rect.width, y: (e.clientY - rect.top) / rect.height };
        card.classList.add('tf-tilting');
        if (!raf) raf = window.requestAnimationFrame(apply);
      });
      card.addEventListener('pointerleave', function () {
        target = null;
        card.classList.remove('tf-tilting');
        card.style.transform = '';
      });
    });
  }

  /* ------------------------------------------------------- floating hearts */
  function initPetals() {
    if (reduceMotion) return;
    var hero = document.querySelector('.tf-hero');
    if (!hero) return;
    var count = window.innerWidth < 768 ? 7 : 14;
    for (var i = 0; i < count; i++) {
      var p = document.createElement('span');
      p.className = 'tf-petal';
      var size = 10 + Math.random() * 20;
      p.style.width = size + 'px';
      p.style.height = size + 'px';
      p.style.left = (Math.random() * 100) + '%';
      p.style.bottom = (-10 - Math.random() * 20) + '%';
      p.style.animationDuration = (12 + Math.random() * 14) + 's';
      p.style.animationDelay = (-Math.random() * 20) + 's';
      hero.appendChild(p);
    }
  }

  /* ---------------------------------------------------------- header state */
  function initHeader() {
    var header = document.querySelector('.site-header');
    if (!header) return;
    var onScroll = function () {
      header.classList.toggle('tf-scrolled', window.scrollY > 12);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  function boot() {
    initProgress();
    initReveal();
    initParallax();
    initTilt();
    initPetals();
    initHeader();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
