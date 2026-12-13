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

// Figure strip images load only once the strip is near the screen, so they never compete with the top of the page.
(function () {
  var strip = document.querySelector('.paper-strip');
  if (!strip) return;
  function load() {
    strip.querySelectorAll('img[data-src]').forEach(function (i) {
      i.sizes = i.getAttribute('data-sizes'); i.srcset = i.getAttribute('data-srcset'); i.src = i.getAttribute('data-src');
      ['data-sizes', 'data-srcset', 'data-src'].forEach(function (a) { i.removeAttribute(a); });
    });
  }
  if (!('IntersectionObserver' in window)) { load(); return; }
  var io = new IntersectionObserver(function (en) {
    if (en[0].isIntersecting) { io.disconnect(); load(); }
  }, { rootMargin: '600px 0px' });
  io.observe(strip);
})();

// Figure strip on the home page: a slow, continuous drift to the left, like the image strip on lsuneworleans.edu.
// It pauses on hover, on keyboard focus, with the Pause button, in a hidden tab and while off screen.
// With reduced motion (or without JavaScript) the strip stays a row that scrolls sideways.
(function () {
  var strip = document.querySelector('.paper-strip');
  if (!strip || !window.requestAnimationFrame) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var vp = strip.querySelector('.strip-viewport'), track = strip.querySelector('.strip-track');
  var btn = strip.querySelector('.strip-toggle');
  var originals = Array.prototype.slice.call(track.children);
  if (!originals.length) return;
  // two silent copies after the originals make the loop seamless on any screen width
  var firstCopy = null;
  for (var c = 0; c < 2; c++) {
    originals.forEach(function (li) {
      var k = li.cloneNode(true);
      k.setAttribute('aria-hidden', 'true');
      k.querySelectorAll('a').forEach(function (a) { a.setAttribute('tabindex', '-1'); });
      if (!firstCopy) firstCopy = k;
      track.appendChild(k);
    });
  }
  vp.classList.add('moving');
  vp.scrollLeft = 0;
  btn.hidden = false;
  var SPEED = 32, x = 0, last = 0, raf = 0;
  var hover = false, focus = false, user = false, onscreen = false;
  function period() { return firstCopy.offsetLeft - originals[0].offsetLeft; }
  function draw() { track.style.transform = 'translate3d(' + x.toFixed(2) + 'px,0,0)'; }
  function frame(t) {
    var dt = last ? Math.min(0.05, (t - last) / 1000) : 0;
    last = t;
    if (!hover && !focus && !user) {
      var p = period();
      x -= SPEED * dt;
      if (-x >= p) x += p;
      draw();
    }
    raf = requestAnimationFrame(frame);
  }
  function run() {
    var go = onscreen && !document.hidden;
    if (go && !raf) { last = 0; raf = requestAnimationFrame(frame); }
    if (!go && raf) { cancelAnimationFrame(raf); raf = 0; }
  }
  vp.addEventListener('mouseenter', function () { hover = true; });
  vp.addEventListener('mouseleave', function () { hover = false; });
  // keyboard: pause, and slide the focused card fully into view
  track.addEventListener('focusin', function (e) {
    focus = true;
    var card = e.target.closest('.strip-card'); if (!card) return;
    var r = card.getBoundingClientRect(), v = vp.getBoundingClientRect();
    if (r.left < v.left + 16) x += (v.left + 16 - r.left);
    else if (r.right > v.right - 16) x -= (r.right - v.right + 16);
    var p = period(); if (x > 0) x -= p; if (-x >= p) x += p;
    draw();
  });
  track.addEventListener('focusout', function () { focus = false; });
  btn.addEventListener('click', function () {
    user = !user;
    btn.setAttribute('aria-pressed', user ? 'true' : 'false');
    btn.textContent = user ? 'Play' : 'Pause';
  });
  document.addEventListener('visibilitychange', run);
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (en) { onscreen = en[0].isIntersecting; run(); }).observe(strip);
  } else { onscreen = true; run(); }
})();
