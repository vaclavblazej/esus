// docs/other_sites.html: a link to a website or a claim (#id) opens the dialog that holds it.
(function () {
  'use strict';
  var pushed = false;

  function sync() {
    var target = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    var dialog = target && target.closest('dialog');
    document.querySelectorAll('dialog[open]').forEach(function (open) { if (open !== dialog) open.close(); });
    document.querySelectorAll('dialog .chosen').forEach(function (row) { row.classList.remove('chosen'); });
    if (!dialog) return;
    if (!dialog.open) dialog.showModal();
    if (target === dialog) dialog.scrollTop = 0;
    else {
      target.classList.add('chosen');
      target.scrollIntoView({ block: 'center' });
    }
  }

  document.querySelectorAll('dialog.site').forEach(function (dialog) {
    dialog.addEventListener('close', function () {
      if (location.hash.slice(1).indexOf(dialog.id) !== 0) return;
      if (pushed) history.back();
      else history.replaceState(history.state, '', location.pathname + location.search);
      pushed = false;
    });
    dialog.addEventListener('click', function (event) {
      if (event.target === dialog || event.target.closest('.site-close')) dialog.close();
    });
  });
  window.addEventListener('hashchange', function () {
    pushed = location.hash.length > 1;
    sync();
  });
  sync();
})();
