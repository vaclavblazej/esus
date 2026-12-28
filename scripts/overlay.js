// Pages open over the current one in a frame, so it keeps its place: the song list when searching from the
// top bar, and on song pages also Chords, Tempo and About. The shade, Escape, the Back button, the same link again
// and the song name (or the search's cross) close the frame; the note leaves the song for the list.
(function () {
  'use strict';
  if (document.documentElement.classList.contains('embedded')) return;
  var bar = document.querySelector('.bar');
  var home = bar.querySelector('.site-title');
  var song = bar.querySelector('h1 .name');
  var links = Array.from(bar.querySelectorAll('.pages a'));
  var root = new URL('.', home.href);
  var search = bar.querySelector('.site-search');
  var input = search.elements.q;
  var cross = search.querySelector('.search-close');
  var overlay = null;
  var frame = null;
  var opener = null; // the link that opened the page
  var searching = false; // the open page is the song list

  // the list as it was left (search.js)
  function lastList() {
    try { return sessionStorage.getItem('list') || ''; } catch (e) { return ''; }
  }
  if (song) home.search = lastList();

  function isList(href) {
    var path = new URL(href).pathname;
    return path === root.pathname || path === root.pathname + 'index.html';
  }

  // a song page has no text in the closed search, so it opens the last one
  function openSearch() {
    var url = new URL('index.html', root);
    url.search = lastList();
    if (input.value) url.searchParams.set('q', input.value);
    else if (!song) url.searchParams.delete('q');
    window.setOver(url.href);
  }

  // The list in the frame has its own search in its hidden top bar, which follows this one.
  function pass(type) {
    var page = frame && frame.contentDocument;
    var form = page && page.querySelector('.site-search');
    if (!form) return;
    form.elements.q.value = input.value;
    (type === 'submit' ? form : form.elements.q).dispatchEvent(new Event(type, { cancelable: true }));
  }

  // Back from a found song shows the same search again
  function keepSearch() {
    var href = searching && frame.contentWindow.location.href;
    if (href && isList(href)) history.replaceState({ overlay: href }, '');
  }

  function samePage(a, b) {
    return new URL(a).pathname === new URL(b).pathname;
  }

  function plain(event) {
    return !event.defaultPrevented && event.button === 0 && !(event.metaKey || event.ctrlKey || event.shiftKey || event.altKey);
  }

  // pages shown over the song; anything else replaces it
  function fits(url) {
    return url.origin === root.origin && /(\/|\.html)$/.test(url.pathname) &&
      (url.pathname.indexOf(root.pathname + 'docs/') === 0 ||
       links.some(function (a) { return new URL(a.href).pathname === url.pathname; }));
  }

  function onKey(event) {
    if (!overlay) return;
    var target = event.target;
    if (event.key === '/' && !target.closest('input:not([type=checkbox], [type=radio]), textarea, select')) {
      var field = target.ownerDocument.querySelector('[aria-keyshortcuts="/"]');
      if (!field || !field.closest('.site-search')) return; // the page has its own search
      event.preventDefault();
      event.stopPropagation();
      if (searching) focusSearch();
      else openSearch();
      return;
    }
    if (event.key !== 'Escape') return;
    // Escape first closes a menu, or clears a search
    if (target.ownerDocument.querySelector('.menu-list:not([hidden])')) return;
    if (target.tagName === 'INPUT' && target.type === 'search' && target.value && target !== input) return;
    event.preventDefault();
    close();
  }

  function onLink(event) {
    var link = event.target.closest('a[href]');
    if (!link || !plain(event) || link.target || !/^https?:$/.test(link.protocol)) return;
    event.preventDefault();
    var url = new URL(link.href);
    // no new history entry, so Back always closes the overlay
    if (fits(url)) {
      if (searching) window.setOver(url.href);
      else frame.contentWindow.location.replace(url.href);
      return;
    }
    keepSearch();
    location.href = url.href;
  }

  function onLoad() {
    var page = frame.contentDocument;
    if (!page) return;
    page.addEventListener('keydown', onKey, true);
    page.addEventListener('click', onLink);
    if (!searching) frame.contentWindow.focus();
    else if (input.value !== (new URL(frame.contentWindow.location.href).searchParams.get('q') || '')) pass('input'); // typed meanwhile
  }

  function focusSearch() {
    if (document.activeElement === input) return;
    input.focus({ preventScroll: true });
    input.select();
  }

  function setSearching(on, text) {
    searching = on;
    bar.querySelector('.bar-in').classList.toggle('searching', on);
    cross.hidden = !on;
    if (input.value !== text) input.value = text;
  }

  function show(href) {
    remove();
    setSearching(isList(href), isList(href) ? new URL(href).searchParams.get('q') || '' : '');
    overlay = document.createElement('div');
    overlay.className = 'overlay';
    var shade = document.createElement('div');
    shade.className = 'overlay-shade';
    shade.addEventListener('click', close);
    frame = document.createElement('iframe');
    frame.name = 'overlay'; // theme.js hides the bar of a page in this frame
    frame.src = href;
    frame.addEventListener('load', onLoad);
    if (searching) i18n.bind(frame, 'title', 'nav.search');
    links.forEach(function (a) {
      if (!samePage(a.href, href)) return;
      a.setAttribute('aria-current', 'page');
      i18n.bind(frame, 'title', a.getAttribute('data-i18n'));
    });
    shade.append(frame);
    overlay.append(shade);
    bar.after(overlay);
    window.coverPage();
    if (searching) focusSearch();
    else frame.focus();
  }

  function remove() {
    if (!overlay) return;
    overlay.remove();
    overlay = frame = null;
    if (song) links.forEach(function (a) { a.removeAttribute('aria-current'); });
  }

  function hide() {
    if (!overlay) return;
    remove();
    setSearching(false, '');
    window.coverPage();
    if (song) home.search = lastList();
    if (!window.openOver()) (opener && opener.offsetParent && opener || song || search.querySelector('button')).focus({ preventScroll: true });
    opener = null;
  }

  // the address of the page open over the song (theme.js opens the settings itself)
  function opened() {
    var over = window.openOver();
    return over === 'settings' ? null : over;
  }

  function close() {
    if (window.openOver()) history.back(); // popstate hides it
    else hide();
  }

  function sync() {
    if (opened()) show(opened());
    else hide();
  }

  input.addEventListener('input', function () {
    if (searching) pass('input');
    else openSearch();
  });
  input.addEventListener('keydown', function (event) {
    var page = event.key === 'ArrowDown' && searching && frame.contentDocument;
    var first = page && page.querySelector('ul.songs:not([hidden]) li:not([hidden]) a');
    if (!first) return;
    event.preventDefault();
    frame.focus();
    first.focus();
  });
  input.addEventListener('change', function () {
    if (!searching) return;
    pass('change');
    keepSearch();
  });
  search.addEventListener('submit', function (event) {
    event.preventDefault();
    if (!searching) {
      openSearch();
    } else if (!input.value.trim()) {
      focusSearch();
    } else {
      input.blur(); // puts away the on-screen keyboard
      pass('submit');
    }
  });
  cross.addEventListener('click', close);
  function openLink(event) {
    var link = event.target.closest('a');
    if (!link || !plain(event)) return;
    event.preventDefault();
    if (opened() && samePage(opened(), link.href)) close();
    else {
      window.setOver(link.href);
      opener = link;
    }
  }
  // theme.js moves it between the bar and the settings
  if (song) bar.querySelector('.pages').addEventListener('click', openLink);
  var tapTempo = document.querySelector('.tap-tempo');
  if (tapTempo) tapTempo.addEventListener('click', openLink);
  if (song) song.addEventListener('click', function (event) {
    if (!plain(event)) return;
    event.preventDefault();
    if (window.openOver()) close();
    else openSearch();
  });
  document.addEventListener('keydown', onKey, true);
  window.addEventListener('popstate', sync);
  document.addEventListener('overlaychange', sync);
  if (opened()) sync();
})();
