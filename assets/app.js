// Filtrování seznamů (psi, feny, stanice, vrhy) – bez diakritiky, hned při psaní.
(function () {
  var input = document.getElementById('list-search');
  if (!input) return;
  var grid = document.getElementById('list-grid');
  var cards = Array.prototype.slice.call(grid.children);
  var count = document.getElementById('list-count');
  var empty = document.getElementById('list-empty');
  function fold(s) {
    return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }
  cards.forEach(function (c) { c._search = fold(c.getAttribute('data-search') || ''); });
  input.addEventListener('input', function () {
    var q = fold(input.value.trim());
    var shown = 0;
    cards.forEach(function (c) {
      var hit = !q || c._search.indexOf(q) !== -1;
      c.style.display = hit ? '' : 'none';
      if (hit) shown++;
    });
    count.textContent = shown + ' z ' + cards.length + ' položek';
    empty.hidden = shown !== 0;
  });
})();
