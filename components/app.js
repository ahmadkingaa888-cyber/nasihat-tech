(function () {
  var btn = document.getElementById('menuBtn');
  var side = document.getElementById('side');
  if (btn && side) {
    btn.addEventListener('click', function () {
      var open = side.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }
  var q = document.getElementById('q');
  var chips = [].slice.call(document.querySelectorAll('.chip[data-group]'));
  var cards = [].slice.call(document.querySelectorAll('.card[data-name]'));
  var count = document.getElementById('count');
  var empty = document.getElementById('empty');
  var titles = [].slice.call(document.querySelectorAll('.gtitle, .glead'));
  if (!cards.length) return;
  function activeGroup() {
    for (var i = 0; i < chips.length; i++) if (chips[i].classList.contains('on')) return chips[i].getAttribute('data-group');
    return '';
  }
  function apply() {
    var term = (q && q.value ? q.value : '').trim();
    var grp = activeGroup();
    var shown = 0;
    cards.forEach(function (c) {
      var ok = true;
      if (term && (c.getAttribute('data-name') || '').indexOf(term) === -1) ok = false;
      if (ok && grp && c.getAttribute('data-group') !== grp) ok = false;
      c.hidden = !ok;
      if (ok) shown++;
    });
    titles.forEach(function (t) { t.hidden = false; });
    if (count) count.textContent = shown;
    if (empty) empty.hidden = shown > 0;
    document.querySelectorAll('.grid').forEach(function (g) {
      var any = [].slice.call(g.querySelectorAll('.card')).some(function (c) { return !c.hidden; });
      var prev = g.previousElementSibling, prev2 = prev ? prev.previousElementSibling : null;
      g.hidden = !any;
      if (prev) prev.hidden = !any;
      if (prev2) prev2.hidden = !any;
    });
  }
  if (q) q.addEventListener('input', apply);
  chips.forEach(function (c) {
    c.addEventListener('click', function () {
      var wasOn = c.classList.contains('on');
      chips.forEach(function (o) { o.classList.remove('on'); });
      if (!wasOn) c.classList.add('on');
      apply();
    });
  });
  apply();
})();
