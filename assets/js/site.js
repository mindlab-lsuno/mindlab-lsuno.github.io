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

/* Header background: a faint network of slowly drifting nodes, with an occasional cyan signal running along a link.
   It echoes the nodes of the logo. Pauses when the header is off screen or the tab is hidden; reduced motion gets a still frame. */
(function () {
  var header = document.querySelector('.site-header');
  if (!header || !window.requestAnimationFrame) return;
  var cv = document.createElement('canvas');
  var ctx = cv.getContext && cv.getContext('2d');
  if (!ctx) return;
  cv.className = 'hdr-fx';
  cv.style.cssText = 'position:absolute;inset:0;z-index:-1;display:block;width:100%;height:100%;pointer-events:none';
  header.style.position = 'relative'; header.style.isolation = 'isolate';
  cv.setAttribute('aria-hidden', 'true');
  header.insertBefore(cv, header.firstChild);

  var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var W = 0, H = 0, LINK = 115, nodes = [], pulses = [];
  var running = false, onScreen = true, raf = 0, last = 0, lastDraw = 0, nextPulse = 0;

  function rand(a, b) { return a + Math.random() * (b - a); }
  function node() {
    var cyan = Math.random() < 0.25;
    return { x: rand(0, W), y: rand(0, H), vx: rand(-8, 8), vy: rand(-4, 4), r: cyan ? rand(1.6, 2.3) : rand(1, 1.8), cyan: cyan };
  }
  function resize() {
    W = header.clientWidth; H = header.clientHeight;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var target = Math.max(10, Math.min(100, Math.round(W * H / 3800)));
    while (nodes.length < target) nodes.push(node());
    nodes.length = target;
    nodes.forEach(function (n) { if (n.x > W) n.x = rand(0, W); if (n.y > H) n.y = rand(0, H); });
    if (!running) draw();
  }
  function move(dt) {
    nodes.forEach(function (n) {
      n.x += n.vx * dt; n.y += n.vy * dt;
      if (n.x < -30) n.x = W + 30; else if (n.x > W + 30) n.x = -30;
      if (n.y < -20) n.y = H + 20; else if (n.y > H + 20) n.y = -20;
    });
    pulses = pulses.filter(function (p) { p.t += dt / p.dur; return p.t < 1; });
  }
  function firePulse() {
    var a = nodes[Math.floor(Math.random() * nodes.length)], best = null, bd = LINK;
    nodes.forEach(function (b) {
      var d = Math.hypot(b.x - a.x, b.y - a.y);
      if (b !== a && d < bd && d > 25 && Math.random() < 0.6) { best = b; bd = d; }
    });
    if (best && pulses.length < 6) pulses.push({ a: a, b: best, t: 0, dur: bd / 70 });
  }
  function draw() {
    ctx.clearRect(0, 0, W, H);
    ctx.lineWidth = 1;
    for (var i = 0; i < nodes.length; i++) {
      for (var k = i + 1; k < nodes.length; k++) {
        var p = nodes[i], q = nodes[k], dx = p.x - q.x, dy = p.y - q.y, d2 = dx * dx + dy * dy;
        if (d2 < LINK * LINK) {
          ctx.strokeStyle = 'rgba(165, 180, 252, ' + ((1 - Math.sqrt(d2) / LINK) * 0.2).toFixed(3) + ')';
          ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.stroke();
        }
      }
    }
    pulses.forEach(function (s) {
      var x = s.a.x + (s.b.x - s.a.x) * s.t, y = s.a.y + (s.b.y - s.a.y) * s.t, f = Math.sin(Math.PI * s.t);
      ctx.fillStyle = 'rgba(34, 211, 238, ' + (0.18 * f).toFixed(3) + ')';
      ctx.beginPath(); ctx.arc(x, y, 6, 0, 6.2832); ctx.fill();
      ctx.fillStyle = 'rgba(165, 243, 252, ' + (0.9 * f).toFixed(3) + ')';
      ctx.beginPath(); ctx.arc(x, y, 1.9, 0, 6.2832); ctx.fill();
    });
    nodes.forEach(function (n) {
      ctx.fillStyle = n.cyan ? 'rgba(34, 211, 238, 0.7)' : 'rgba(224, 231, 255, 0.5)';
      ctx.beginPath(); ctx.arc(n.x, n.y, n.r, 0, 6.2832); ctx.fill();
    });
  }
  function frame(ts) {
    if (!running) return;
    raf = requestAnimationFrame(frame);
    if (ts - lastDraw < 32) return;                     // about 30 frames a second is plenty for slow drift
    var dt = Math.min(0.1, (ts - last) / 1000);
    last = lastDraw = ts;
    if (ts > nextPulse) { firePulse(); nextPulse = ts + rand(700, 1600); }
    move(dt); draw();
  }
  function start() {
    if (running || still || !onScreen || document.hidden) return;
    running = true; last = lastDraw = performance.now(); raf = requestAnimationFrame(frame);
  }
  function stop() { running = false; cancelAnimationFrame(raf); }

  resize();
  cv.classList.add('on');
  if (window.ResizeObserver) new ResizeObserver(resize).observe(header);
  else window.addEventListener('resize', resize);
  if (still) return;
  if (window.IntersectionObserver) {
    new IntersectionObserver(function (es) { onScreen = es[0].isIntersecting; onScreen ? start() : stop(); }).observe(header);
  }
  document.addEventListener('visibilitychange', function () { document.hidden ? stop() : start(); });
  start();
})();
