// Mobilní menu: hamburger sbalí/rozbalí navigaci, šipky u položek podnabídky.
(function () {
  var toggle = document.querySelector('.menu-toggle');
  var nav = document.getElementById('main-nav');
  function closeMenu() {
    document.body.classList.remove('menu-open');
    if (toggle) {
      toggle.setAttribute('aria-expanded', 'false');
      toggle.textContent = '☰';
    }
  }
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
      var willOpen = !item.classList.contains('open');
      // akordeon: ostatní podnabídky zavřít, ať menu není nekonečné
      document.querySelectorAll('.nav-item.open').forEach(function (other) {
        other.classList.remove('open');
        var b = other.querySelector('.sub-toggle');
        if (b) b.setAttribute('aria-expanded', 'false');
      });
      item.classList.toggle('open', willOpen);
      btn.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
    });
  });
  // po kliku na odkaz, klávese Escape nebo kliku mimo hlavičku menu zavřít
  if (nav) {
    nav.addEventListener('click', function (e) {
      if (e.target.closest('a')) closeMenu();
    });
  }
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeMenu();
  });
  document.addEventListener('click', function (e) {
    if (document.body.classList.contains('menu-open') &&
        !e.target.closest('.site-header')) closeMenu();
  });
})();

// Dynamika jako Ze Sulické tvrze: sekce a karty se při posouvání jemně objeví.
// Třídu .reveal přidává až JS, takže bez JS je vše viditelné.
(function () {
  var els = document.querySelectorAll(
    '.hero-text,.hero-slideshow,.stats div,.section-head,.news-card,' +
    '.committee-card,.dog-card,.litter-card,.landing-card,.quick-links,' +
    '.cta-band,.article,.prose,.page-head');
  if (!('IntersectionObserver' in window) ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  // Prvky viditelné hned při načtení se neskrývají vůbec (dřív stránka
  // vypadala prázdná, dokud se neposunula); animují se jen ty pod ohybem.
  var vh = window.innerHeight || document.documentElement.clientHeight;
  var below = [];
  els.forEach(function (el) {
    var r = el.getBoundingClientRect();
    if (r.top < vh && r.bottom > 0) return;
    el.classList.add('reveal');
    below.push(el);
  });
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (en.isIntersecting) {
        en.target.classList.add('visible');
        io.unobserve(en.target);
      }
    });
  }, { threshold: 0, rootMargin: '0px 0px 60px 0px' });
  below.forEach(function (el) { io.observe(el); });
  // Pojistka: cokoli je ve výřezu, musí být vidět i bez posouvání.
  setTimeout(function () {
    below.forEach(function (el) {
      var r = el.getBoundingClientRect();
      if (r.top < (window.innerHeight || vh) && r.bottom > 0) {
        el.classList.add('visible');
      }
    });
  }, 800);
})();

// Hero slideshow: automatické střídání fotek, tečky a šipky, pauza při najetí.
(function () {
  var box = document.getElementById('hero-slideshow');
  if (!box) return;
  var slides = Array.prototype.slice.call(box.querySelectorAll('.hero-slide'));
  var dots = Array.prototype.slice.call(box.querySelectorAll('.hero-dot'));
  if (slides.length < 2) return;
  // Startovní fotku vybírá náhodně inline skript na homepage; tady ji převezmeme.
  var i = slides.findIndex(function (s) { return s.classList.contains('active'); });
  if (i < 0) i = Math.floor(Math.random() * slides.length);
  var timer = null;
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
  show(i);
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

// Automatické počty: statistiky a počty položek se počítají z karet v seznamech,
// takže při přidání/odebrání záznamu není potřeba ručně přepisovat čísla.
// Při selhání načtení zůstane statická hodnota z HTML.
(function () {
  function countCards(doc) {
    var n = doc.querySelectorAll('.dog-card, .litter-card').length;
    return n > 0 ? n : null;
  }
  // Stránky seznamů: přepiš „Aktuálně X …“ i „X položek“ podle skutečného počtu karet.
  var listCount = document.getElementById('list-count');
  if (listCount) {
    var own = countCards(document);
    if (own !== null) {
      listCount.textContent = own + ' položek';
      // Jen odstavec s počtem – první odstavec v hlavičce je GDPR upozornění
      // s odkazem, jeho textContent by odkaz smazal.
      var heads = document.querySelectorAll('.page-head p');
      Array.prototype.forEach.call(heads, function (head) {
        if (/Aktuálně\s+\d+/.test(head.textContent)) {
          head.innerHTML = head.innerHTML.replace(/Aktuálně\s+\d+/, 'Aktuálně ' + own);
        }
      });
    }
  }
  // Titulní stránka: statistiky načti ze stránek seznamů a spočítej karty.
  var stats = document.querySelectorAll('.stats a[href] strong');
  if (stats.length && window.fetch && window.DOMParser) {
    Array.prototype.forEach.call(stats, function (strong) {
      var href = strong.parentNode.getAttribute('href');
      if (!href) return;
      fetch(href).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.text();
      }).then(function (html) {
        var doc = new DOMParser().parseFromString(html, 'text/html');
        var n = countCards(doc);
        if (n !== null) strong.textContent = n;
      }).catch(function () { /* zůstane statická hodnota */ });
    });
  }
})();

// Fotky na kartách (psi, feny, stanice, aktuality): celá fotka bez ořezu,
// kolem ní rozmazané pozadí z téže fotky, aby psům nechyběla hlava ani
// tlapky. Platí automaticky i pro nově přidané karty ve stejné struktuře.
(function () {
  var logo = '/assets/uploads/fotky/web/Lagotto_kulate_logo_800px.png';
  var imgs = document.querySelectorAll('.dog-card > img, .news-card img');
  Array.prototype.forEach.call(imgs, function (img) {
    var src = img.currentSrc || img.getAttribute('src');
    if (!src || !img.parentNode) return;
    // Karta bez fotky: stará zástupná fotka (nn*.jpg) se nahradí novým
    // kulatým logem klubu, bez rozmazaného pozadí.
    var isLogo = src.indexOf('Lagotto_kulate_logo') !== -1 ||
      /\/nn(?:-\d+)?\.jpg$/.test(src);
    if (isLogo && src.indexOf('Lagotto_kulate_logo') === -1) {
      img.setAttribute('src', logo);
      src = logo;
    }
    var wrap = document.createElement('span');
    wrap.className = isLogo ? 'card-photo card-photo--logo' : 'card-photo';
    if (!isLogo) {
      wrap.style.setProperty('--photo-bg',
        'url("' + src.replace(/\\/g, '\\\\').replace(/"/g, '\\"') + '")');
    }
    img.parentNode.insertBefore(wrap, img);
    wrap.appendChild(img);
  });
})();
