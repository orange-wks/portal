// トップ: 話題で絞る、もっと見る
(function () {
  var cards = Array.from(document.querySelectorAll('#list .card'));
  var more = document.querySelector('#list .more');
  var chips = Array.from(document.querySelectorAll('.chips button'));
  if (!cards.length || !more) return;
  var LIMIT = 9, topic = 'すべて', all = false;
  function draw() {
    var hit = cards.filter(function (c) {
      return topic === 'すべて' || (topic === 'おすすめ' ? 'featured' in c.dataset : c.dataset.topic === topic);
    });
    cards.forEach(function (c) { c.hidden = true; });
    hit.forEach(function (c, i) { c.hidden = !all && i >= LIMIT; });
    more.hidden = all || hit.length <= LIMIT;
  }
  chips.forEach(function (b) {
    b.addEventListener('click', function () {
      topic = b.textContent;
      all = false;
      chips.forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
      draw();
    });
  });
  more.addEventListener('click', function () {
    var first = cards.filter(function (c) { return !c.hidden; }).length;
    all = true;
    draw();
    var next = cards.filter(function (c) { return !c.hidden; })[first];
    if (next) next.focus({ preventScroll: true });
  });
  draw();
})();

// 記事: 読んでいる所の目次に印を付ける
(function () {
  var links = Array.from(document.querySelectorAll('.p-toc a'));
  if (!links.length) return;
  var heads = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
  function mark() {
    var now = -1;
    var line = 100;    // 押した見出しは上から 24px に来る。短い節の次の見出しまで数えない高さ
    heads.forEach(function (h, i) { if (h && h.getBoundingClientRect().top < line) now = i; });
    if (scrollY + innerHeight >= document.documentElement.scrollHeight - 2) now = heads.length - 1;
    links.forEach(function (a, i) { a.classList.toggle('on', i === now); });
  }
  addEventListener('scroll', mark, { passive: true });
  mark();
})();
