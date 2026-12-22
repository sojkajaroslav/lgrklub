// Mobilní menu: hamburger sbalí/rozbalí navigaci, šipky u položek podnabídky.
(function () {
  var toggle = document.querySelector('.menu-toggle');
  if (toggle) {
    toggle.addEventListener('click', function () {
      var open = document.body.classList.toggle('menu-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.textContent = open ? '✕' : '☰';
    });
  }
  document.querySelectorAll('.sub-toggle').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var item = btn.closest('.nav-item');
      var open = item.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  });
})();

// Hero slideshow: automatické střídání fotek, tečky a šipky, pauza při najetí.
(function () {
  var box = document.getElementById('hero-slideshow');
  if (!box) return;
  var slides = Array.prototype.slice.call(box.querySelectorAll('.hero-slide'));
  var dots = Array.prototype.slice.call(box.querySelectorAll('.hero-dot'));
  if (slides.length < 2) return;
  var i = 0, timer = null;
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function show(n) {
    i = (n + slides.length) % slides.length;
    slides.forEach(function (s, k) { s.classList.toggle('active', k === i); });
    dots.forEach(function (d, k) { d.classList.toggle('active', k === i); });
  }
  function play() {
    if (reduced || timer) return;
    timer = setInterval(function () { show(i + 1); }, 4500);
  }
  function pause() { clearInterval(timer); timer = null; }
  function restart() { pause(); play(); }
  box.querySelector('.hero-prev').addEventListener('click', function () { show(i - 1); restart(); });
  box.querySelector('.hero-next').addEventListener('click', function () { show(i + 1); restart(); });
  dots.forEach(function (d) {
    d.addEventListener('click', function () { show(+d.getAttribute('data-slide')); restart(); });
  });
  box.addEventListener('mouseenter', pause);
  box.addEventListener('mouseleave', play);
  box.addEventListener('focusin', pause);
  box.addEventListener('focusout', play);
  play();
})();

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
