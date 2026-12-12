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

// Motion: a looping flow video on the research page and a gentle fade-in as content scrolls into view.
// Both are skipped when the visitor asks for reduced motion, and nothing is hidden without JavaScript.
(function () {
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || !('IntersectionObserver' in window)) return;
  var saveData = navigator.connection && navigator.connection.saveData;

  // looping video over the still image; plays only while on screen
  if (!saveData) {
    document.querySelectorAll('figure[data-loop]').forEach(function (fig) {
      var media = fig.querySelector('.media');
      var img = media && media.querySelector('img');
      if (!img) return;
      var v = document.createElement('video');
      v.muted = true; v.loop = true; v.playsInline = true; v.preload = 'none';
      v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.setAttribute('aria-hidden', 'true');
      v.src = fig.getAttribute('data-loop');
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
