(function () {
  var q = document.getElementById('q');
  var band = document.getElementById('band');
  var chips = [].slice.call(document.querySelectorAll('.chip[data-brand]'));
  var cards = [].slice.call(document.querySelectorAll('.card[data-price]'));
  var empty = document.getElementById('empty');
  var count = document.getElementById('count');
  if (!cards.length) return;
  function activeBrand() {
    for (var i = 0; i < chips.length; i++) if (chips[i].classList.contains('on')) return chips[i].getAttribute('data-brand');
    return '';
  }
  function apply() {
    var term = (q && q.value ? q.value : '').trim();
    var brand = activeBrand();
    var range = band ? band.value : '';
    var lo = 0, hi = Infinity;
    if (range) {
      var p = range.split('-');
      lo = parseInt(p[0], 10) || 0;
      hi = p[1] === '+' ? Infinity : (parseInt(p[1], 10) || Infinity);
    }
    var shown = 0;
    cards.forEach(function (c) {
      var ok = true;
      if (term && (c.getAttribute('data-name') || '').indexOf(term) === -1) ok = false;
      if (ok && brand && c.getAttribute('data-brand') !== brand) ok = false;
      if (ok) {
        var price = parseInt(c.getAttribute('data-price'), 10) || 0;
        if (!(price >= lo && price <= hi)) ok = false;
      }
      c.hidden = !ok;
      if (ok) shown++;
    });
    if (empty) empty.hidden = shown > 0;
    if (count) count.textContent = shown;
  }
  if (q) q.addEventListener('input', apply);
  if (band) band.addEventListener('change', apply);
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
