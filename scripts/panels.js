// How to play and Info on song pages: each button opens its panel below the row, one at a time.
(function () {
  'use strict';
  var buttons = Array.from(document.querySelectorAll('.song-buttons button'));

  function panel(button) { return document.getElementById(button.getAttribute('aria-controls')); }

  buttons.forEach(function (button) {
    button.addEventListener('click', function () {
      var opening = panel(button).hidden;
      buttons.forEach(function (b) {
        var open = opening && b === button;
        panel(b).hidden = !open;
        b.setAttribute('aria-expanded', String(open));
      });
    });
  });
})();
