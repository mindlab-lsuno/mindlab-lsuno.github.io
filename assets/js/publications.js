// Publication filters: free-text search, type, topic and "selected". Without JavaScript the full list is shown.
(function () {
  var box = document.querySelector('.filters');
  if (!box) return;
  box.hidden = false;
  var q = document.getElementById('pub-q');
  var count = document.getElementById('pub-count');
  var items = Array.prototype.slice.call(document.querySelectorAll('.year-group .pub, .earlier .pub'));
  var earlier = document.querySelector('.earlier');
  var state = { type: '', tag: '', selected: '' };
  items.forEach(function (li) { li._text = li.textContent.toLowerCase(); });

  function apply() {
    var words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
    var n = 0;
    items.forEach(function (li) {
      var ok = (!state.type || li.dataset.type === state.type) &&
               (!state.tag || (' ' + li.dataset.tags + ' ').indexOf(' ' + state.tag + ' ') >= 0) &&
               (!state.selected || li.dataset.selected === '1') &&
               words.every(function (w) { return li._text.indexOf(w) >= 0; });
      li.hidden = !ok;
      if (ok) n++;
    });
    document.querySelectorAll('.year-group').forEach(function (g) {
      g.hidden = !g.querySelector('.pub:not([hidden])');
    });
    var filtering = words.length || state.type || state.tag || state.selected;
    if (earlier) {
      var any = earlier.querySelector('.pub:not([hidden])');
      earlier.hidden = !any;
      if (filtering && any && words.length) earlier.open = true;
    }
    count.textContent = filtering ? n + (n === 1 ? ' publication' : ' publications') + ' match.' : items.length + ' publications.';
  }

  box.addEventListener('click', function (e) {
    var c = e.target.closest('.chip');
    if (!c) return;
    var f = c.dataset.filter;
    if (f === 'selected') {
      var on = c.getAttribute('aria-pressed') !== 'true';
      c.setAttribute('aria-pressed', on ? 'true' : 'false');
      state.selected = on ? '1' : '';
      if (on) {
        state.type = '';
        box.querySelectorAll('.chip[data-filter="type"]').forEach(function (b) {
          b.setAttribute('aria-pressed', b.dataset.value === '' ? 'true' : 'false');
        });
      }
    } else {
      box.querySelectorAll('.chip[data-filter="' + f + '"]').forEach(function (b) {
        b.setAttribute('aria-pressed', b === c ? 'true' : 'false');
      });
      state[f] = c.dataset.value;
      if (f === 'type') {
        state.selected = '';
        var s = box.querySelector('.chip[data-filter="selected"]');
        if (s) s.setAttribute('aria-pressed', 'false');
      }
    }
    apply();
  });
  q.addEventListener('input', apply);
  apply();
})();
