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
