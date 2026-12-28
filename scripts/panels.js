// How to play and Info on song pages: each button opens its panel below the row, one at a time.
// The open one is kept in the address (#how, #info), so a reload, a link or Back shows it again.
(function () {
  'use strict';
  var buttons = Array.from(document.querySelectorAll('.song-buttons button'));

  function panel(button) { return document.getElementById(button.getAttribute('aria-controls')); }
  function hash(button) { return '#' + panel(button).id.replace('song-', ''); }

  function show(button) {
    buttons.forEach(function (b) {
      panel(b).hidden = b !== button;
      b.setAttribute('aria-expanded', String(b === button));
    });
  }

  function load() {
    show(buttons.filter(function (b) { return hash(b) === location.hash; })[0]);
  }

  buttons.forEach(function (button) {
    button.addEventListener('click', function () {
      var opening = panel(button).hidden;
      show(opening ? button : null);
      history.replaceState(history.state, '', location.pathname + location.search + (opening ? hash(button) : ''));
    });
  });
  document.addEventListener('keydown', function (event) {
    var open = buttons.filter(function (b) { return !panel(b).hidden; })[0];
    if (event.key !== 'Escape' || !open || window.openOver() || event.target.closest('.menu, .suggest, input, textarea')) return;
    open.click();
    open.focus();
  });
  window.addEventListener('hashchange', load);
  load();
})();
