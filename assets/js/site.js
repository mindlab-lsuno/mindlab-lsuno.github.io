// Mobile menu and BibTeX toggles. The site works without JavaScript; this only adds conveniences.
(function () {
  var btn = document.querySelector('.nav-toggle');
  var nav = document.getElementById('site-nav');
  if (btn && nav) {
    btn.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.bib-btn');
    if (!b) return;
    var pre = b.closest('.pub-body').querySelector('.bib');
    if (!pre) return;
    var show = pre.hasAttribute('hidden');
    if (show) { pre.removeAttribute('hidden'); } else { pre.setAttribute('hidden', ''); }
    b.setAttribute('aria-expanded', show ? 'true' : 'false');
  });
})();

// Motion: a looping flow video wherever the flow figure appears and a gentle fade-in as content scrolls into view.
// Both are skipped when the visitor asks for reduced motion, and nothing is hidden without JavaScript.
(function () {
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || !('IntersectionObserver' in window)) return;
  var saveData = navigator.connection && navigator.connection.saveData;

  // looping video over the still image; plays only while on screen
  if (!saveData) {
    document.querySelectorAll('.media[data-loop]').forEach(function (media) {
      var img = media.querySelector('img');
      if (!img) return;
      var v = document.createElement('video');
      v.muted = true; v.loop = true; v.playsInline = true; v.preload = 'none';
      v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.setAttribute('aria-hidden', 'true');
      v.src = media.getAttribute('data-loop');
      v.addEventListener('playing', function () { media.classList.add('playing'); });
      media.appendChild(v);
      new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) { var p = v.play(); if (p && p.catch) p.catch(function () {}); }
          else { v.pause(); }
        });
      }, { threshold: 0.2 }).observe(media);
    });
  }

  // fade-in for content below the first screen
  var layout = '.two-col, .two-col > div, .areas, .area-grid, .cv-cols, .prose';
  function units(el) {
    if (el.matches('ul, ol')) return Array.prototype.slice.call(el.children);
    if (el.matches(layout)) {
      var out = [];
      Array.prototype.forEach.call(el.children, function (c) { out = out.concat(units(c)); });
      return out;
    }
    return [el];
  }
  var items = [];
  document.querySelectorAll('main > section:not(:first-child) > .wrap').forEach(function (w) {
    Array.prototype.forEach.call(w.children, function (c) { items = items.concat(units(c)); });
  });
  var fold = window.innerHeight * 0.92;
  items = items.filter(function (el) { return el.getBoundingClientRect().top > fold; });
  if (!items.length) return;
  var io = new IntersectionObserver(function (entries) {
    var n = 0;
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      e.target.style.transitionDelay = Math.min(n++ * 70, 280) + 'ms';
      e.target.classList.add('in');
      io.unobserve(e.target);
    });
  }, { rootMargin: '0px 0px -6% 0px' });
  items.forEach(function (el) { el.classList.add('reveal'); io.observe(el); });
})();

// Research showcase on the home page: previous and next buttons, dots and a counter over a scroll-snap strip.
// Without JavaScript the slides still scroll sideways.
(function () {
  var box = document.querySelector('.showcase');
  if (!box) return;
  var strip = box.querySelector('.slides');
  var slides = Array.prototype.slice.call(strip.querySelectorAll('.slide'));
  if (slides.length < 2) return;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cur = 0, timer = 0;
  function btn(text, label) {
    var b = document.createElement('button');
    b.type = 'button'; b.textContent = text; b.setAttribute('aria-label', label);
    return b;
  }
  var ctl = document.createElement('div'); ctl.className = 'show-ctl';
  var prev = btn('‹', 'Previous slide'), next = btn('›', 'Next slide');
  var dots = document.createElement('div'); dots.className = 'dots';
  var count = document.createElement('span'); count.className = 'show-count'; count.setAttribute('aria-live', 'polite');
  slides.forEach(function (s, i) {
    var d = btn('', 'Show slide ' + (i + 1) + ' of ' + slides.length);
    d.addEventListener('click', function () { go(i); });
    dots.appendChild(d);
  });
  ctl.appendChild(prev); ctl.appendChild(dots); ctl.appendChild(next); ctl.appendChild(count);
  box.appendChild(ctl);
  function step() { return slides[1].offsetLeft - slides[0].offsetLeft; }
  function set(i) {
    cur = i;
    Array.prototype.forEach.call(dots.children, function (d, k) { d.setAttribute('aria-current', k === i ? 'true' : 'false'); });
    count.textContent = (i + 1) + ' / ' + slides.length;
  }
  function go(i) {
    i = (i + slides.length) % slides.length;
    strip.scrollTo({ left: i * step(), behavior: reduce ? 'auto' : 'smooth' });
    set(i);
  }
  prev.addEventListener('click', function () { go(cur - 1); });
  next.addEventListener('click', function () { go(cur + 1); });
  strip.addEventListener('scroll', function () {
    clearTimeout(timer);
    timer = setTimeout(function () {
      var i = Math.round(strip.scrollLeft / step());
      if (i !== cur && i >= 0 && i < slides.length) set(i);
    }, 80);
  });
  strip.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowRight') { e.preventDefault(); go(cur + 1); }
    if (e.key === 'ArrowLeft') { e.preventDefault(); go(cur - 1); }
  });
  set(0);
})();
