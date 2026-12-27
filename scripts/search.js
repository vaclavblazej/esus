// The song list: filter by title and artist as you type in the top bar's search and by the facets
// (the tags in data-tags, the state in data-state). Only complete songs are shown at first; when few songs match,
// those in other states and then extras are listed below them.
(function () {
  'use strict';
  var FEW = 10;
  var form = document.querySelector('form.search');
  var list = document.querySelector('ul.songs:not(.more)');
  var more = document.querySelector('ul.songs.more');
  if (!form || !list || !more) return;
  // hidden when the list is open over another page; overlay.js then passes on what is typed there
  var search = document.querySelector('.site-search');
  var input = search.elements.q;
  var extras = form.querySelector('input[type=checkbox][data-tag]');
  var extrasTag = extras.dataset.tag;
  var rule = document.querySelector('hr.more');
  var count = document.querySelector('.count');
  var empty = document.querySelector('.empty');

  // case- and diacritics-insensitive: "Tři kříže" -> "tri krize"
  function fold(text) {
    return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }

  var langs = Array.from(form.elements.lang, function (r) { return r.value; }).filter(Boolean);

  // both lists in one, sorted by the folded song name, then the artist
  var items = Array.prototype.map.call(document.querySelectorAll('ul.songs li'), function (li) {
    var tags = li.dataset.tags.split(' ');
    return { li: li, text: fold(li.querySelector('a').textContent), tags: tags, lang: tags.filter(function (tag) { return langs.indexOf(tag) >= 0; })[0], state: li.dataset.state, level: li.dataset.level, extra: tags.indexOf(extrasTag) >= 0 };
  }).sort(function (a, b) { return a.text < b.text ? -1 : a.text > b.text ? 1 : 0; });

  function chosen(name) {
    return form.querySelector('input[name=' + name + ']:checked').value;
  }

  var ANY = 'all'; // any state, in the address
  // the state chosen at first, left out of the address
  var usual = form.querySelector('input[name=state][checked]').value;

  function update() {
    var words = fold(input.value).split(/\s+/).filter(Boolean);
    var lang = chosen('lang');
    var state = chosen('state');
    var level = chosen('level');
    var matching = items.filter(function (item) {
      return (!lang || item.tags.indexOf(lang) >= 0) &&
        (!level || item.level === level) &&
        words.every(function (word) { return item.text.indexOf(word) >= 0; });
    });
    function inState(item) { return !state || item.state === state; }
    function allowed(item) { return extras.checked || !item.extra; }
    var main = matching.filter(function (item) { return inState(item) && allowed(item); });
    var below = [];
    // a state other than the usual one was chosen on purpose, so it stays
    function add(test) {
      if (main.length + below.length >= FEW) return;
      below = below.concat(matching.filter(function (item) {
        return main.indexOf(item) < 0 && below.indexOf(item) < 0 && (state === usual || inState(item)) && test(item);
      }));
    }
    add(allowed);
    add(function () { return true; });
    items.forEach(function (item) { item.li.hidden = true; });
    main.forEach(function (item) { item.li.hidden = false; list.append(item.li); });
    below.forEach(function (item) { item.li.hidden = false; more.append(item.li); });
    var shown = main.concat(below);
    // the language is shown when it differs among the songs, the state unless it is the chosen one
    var oneLang = shown.every(function (item) { return item.lang === shown[0].lang; });
    [[list, main], [more, below]].forEach(function (part) {
      part[0].classList.toggle('one-lang', oneLang);
      part[0].classList.toggle('chosen-level', !!level);
      part[0].classList.toggle('no-extras', !part[1].some(function (item) { return item.extra; }));
      part[0].classList.toggle('chosen-state', !!state && part[1].every(inState));
    });
    rule.hidden = more.hidden = below.length === 0;
    count.textContent = '';
    count.append(i18n.bind(document.createElement('span'), 'text', 'list.count', { n: main.length }));
    if (below.length) {
      count.append(', ', i18n.bind(document.createElement('span'), 'text', 'list.moreCount', { n: below.length }));
    }
    empty.hidden = shown.length > 0;
    try { sessionStorage.setItem('list', address().search); } catch (e) { /* storage unavailable */ }
    return shown;
  }

  // the search and the facets live in the address, so a link, the back button or
  // leaving a song (overlay.js) keeps them
  function address() {
    var url = new URL(location.href);
    if (input.value.trim()) url.searchParams.set('q', input.value.trim());
    else url.searchParams.delete('q');
    if (extras.checked) url.searchParams.set(extras.name, '1');
    else url.searchParams.delete(extras.name);
    ['lang', 'level'].forEach(function (name) {
      if (chosen(name)) url.searchParams.set(name, chosen(name));
      else url.searchParams.delete(name);
    });
    if (chosen('state') !== usual) url.searchParams.set('state', chosen('state') || ANY);
    else url.searchParams.delete('state');
    return url;
  }

  function save() {
    history.replaceState(history.state, '', address().href);
  }

  function pick(name, value) {
    var radios = Array.from(form.querySelectorAll('input[name=' + name + ']'));
    (radios.find(function (r) { return r.value === value; }) || radios.find(function (r) { return r.defaultChecked; })).checked = true;
  }

  function load() {
    var params = new URLSearchParams(location.search);
    input.value = params.get('q') || '';
    extras.checked = params.get(extras.name) === '1';
    pick('lang', params.get('lang') || '');
    pick('level', params.get('level') || '');
    pick('state', params.get('state') === ANY ? '' : params.get('state') || usual);
  }

  input.addEventListener('input', function () {
    if (window.openOver()) history.back(); // the settings cover the list
    update();
  });
  // the list already matches the text; rebuilding it would swallow the click that left the field
  input.addEventListener('change', save);
  form.addEventListener('change', function () {
    save();
    update();
  });
  form.addEventListener('submit', function (event) { event.preventDefault(); });
  search.addEventListener('submit', function (event) {
    event.preventDefault();
    if (!input.value.trim()) {
      input.focus();
      return;
    }
    var shown = update();
    save();
    if (shown.length === 1) shown[0].li.querySelector('a').click();
    else input.blur();
  });
  input.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && input.value) {
      input.value = '';
      save();
      update();
    }
  });

  load();
  form.hidden = false;
  update();
  // not on touch screens, where the on-screen keyboard would cover the list
  if (matchMedia('(pointer: fine)').matches && document.activeElement === document.body) {
    input.focus({ preventScroll: true });
  }
})();
