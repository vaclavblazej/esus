// A hint bubble for chords (with the diagram from chords.js) and rests: shown on hover with a mouse and on tap on touch screens.
(function () {
  'use strict';
  var HALF_BEATS = { '.': 4, ';': 6, "'": 2, '"': 1 };

  // the length of a chord in a tuplet, in half beats as a fraction ("4/3")
  function tupletBeats(length) {
    var parts = length.split('/');
    var top = +parts[0];
    var bottom = 2 * (parts[1] || 1);
    if (top * 2 % bottom === 0) return beats(top * 2 / bottom);
    if (top % 2 === 0) {
      top /= 2;
      bottom /= 2;
    }
    var whole = Math.floor(top / bottom);
    var s = (whole ? whole + ' ' : '') + top % bottom + '/' + bottom;
    return whole ? i18n.t('beats.count', { n: top / bottom, s: s }) : i18n.t('beats.part', { s: s });
  }

  function beats(halves) {
    if (halves === 1) return i18n.t('beats.half');
    return i18n.t('beats.count', { n: halves / 2, s: Math.floor(halves / 2) + (halves % 2 ? '½' : '') });
  }
  var tip = null;
  var mouse = false;

  function target(node) {
    var el = node && node.closest && node.closest('pre .chord, pre .rest, pre .dur');
    while (el && el.matches('.dur')) {
      el = el.parentNode.classList.contains('gap') ? el.parentNode : el;
      el = el.previousElementSibling;
    }
    return el;
  }

  // read at show time, so a transposed chord shows its current name
  function describe(el) {
    var next = el.nextElementSibling;
    if (next && next.classList.contains('gap')) next = next.firstElementChild;
    var mark = next && next.classList.contains('dur') ? next.textContent : '';
    var rest = el.classList.contains('rest');
    var length = el.dataset.length;
    if (!mark && !length) return { chord: el.textContent, mark: '', text: i18n.t(rest ? 'beats.restWhole' : 'beats.whole') };
    var halves = Array.from(mark).reduce(function (sum, c) { return sum + HALF_BEATS[c]; }, 0);
    var args = { chord: el.textContent, beats: length ? tupletBeats(length) : beats(halves) };
    return { chord: el.textContent, mark: length ? '' : mark, text: i18n.t(rest ? 'beats.rest' : 'beats.chord', args) };
  }

  function hide() {
    if (tip) tip.remove();
    tip = null;
  }

  function show(el) {
    hide();
    var d = describe(el);
    tip = document.createElement('span');
    tip.className = 'beat-tip';
    tip.setAttribute('role', 'status');
    var chord = document.createElement('b');
    chord.append(window.chordName(d.chord), d.mark);
    tip.append(chord, d.text);
    var diagram = el.dataset.chord && window.chordHint(el.dataset.chord);
    if (diagram) tip.append(diagram);
    tip.owner = el;
    document.body.append(tip);
    var r = el.getBoundingClientRect();
    var width = tip.offsetWidth;
    var height = tip.offsetHeight;
    var right = document.documentElement.clientWidth - width - 8;
    var highest = Math.max(0, document.querySelector('.bar').getBoundingClientRect().bottom);
    var lowest = window.innerHeight - height;
    var left = Math.max(8, Math.min(r.left + r.width / 2 - width / 2, right));
    var top = r.top - height - 6;
    if (top < highest) top = r.bottom + 6;
    if (top > lowest) {
      // no room above or below: beside the chord, or over it when the window is too narrow
      top = Math.max(highest + 4, Math.min(r.top + r.height / 2 - height / 2, lowest - 4));
      if (r.right + 6 <= right) left = r.right + 6;
      else if (r.left - 6 - width >= 8) left = r.left - 6 - width;
    }
    tip.style.left = left + window.scrollX + 'px';
    tip.style.top = top + window.scrollY + 'px';
  }

  document.addEventListener('pointerdown', function (e) {
    mouse = e.pointerType === 'mouse';
  });
  document.addEventListener('pointerover', function (e) {
    if (e.pointerType !== 'mouse') return;
    var el = target(e.target);
    if (el && (!tip || tip.owner !== el)) show(el);
  });
  document.addEventListener('pointerout', function (e) {
    if (e.pointerType !== 'mouse' || !tip) return;
    if (target(e.relatedTarget) !== tip.owner) hide();
  });
  // touch: a tap shows the bubble, a second tap or a tap elsewhere hides it
  document.addEventListener('click', function (e) {
    if (mouse) return;
    var el = target(e.target);
    var again = tip && tip.owner === el;
    hide();
    if (el && !again) show(el);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') hide();
  });
  // the bubble moves with the page; a tab scrolled sideways would leave it behind
  document.addEventListener('scroll', function (e) {
    if (e.target !== document) hide();
  }, true);
  window.addEventListener('resize', hide);
  document.addEventListener('langchange', hide);
})();
