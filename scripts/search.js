// The song list: filter by title and artist as you type in the top bar's search and by the facets
// (the tags in data-tags, the state in data-state). Only songs that are done are shown at first; when few songs match,
// those in other states and then extras are listed below them. A search also lists songs outside the other facets
// there, and when no song has all its words, those with the most of them.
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
  var showAll = document.querySelector('.show-all');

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

  function chosen(name) { return window.facets.get(form, name); }

  var ANY = 'all'; // any state, in the address
  // the state chosen at first, left out of the address
  var usual = form.querySelector('input[name=state][checked]').value;

  function update() {
    var words = fold(input.value).split(/\s+/).filter(Boolean);
    var lang = chosen('lang');
    var states = chosen('state');
    var level = chosen('level');
    var named = items.filter(function (item) {
      return words.every(function (word) { return item.text.indexOf(word) >= 0; });
    });
    var matching = named.filter(function (item) {
      return (!lang.length || lang.indexOf(item.lang) >= 0) && (!level.length || level.indexOf(item.level) >= 0);
    });
    function inState(item) { return !states.length || states.indexOf(item.state) >= 0; }
    function allowed(item) { return extras.checked || !item.extra; }
    var main = matching.filter(function (item) { return inState(item) && allowed(item); });
    var below = [];
    // a state other than the usual one was chosen on purpose, so it stays
    function add(test) {
      if (main.length + below.length >= FEW) return;
      below = below.concat(matching.filter(function (item) {
        return main.indexOf(item) < 0 && below.indexOf(item) < 0 && (states.join() === usual || inState(item)) && test(item);
      }));
    }
    add(allowed);
    add(function () { return true; });
    if (words.length && main.length + below.length < FEW) {
      below = below.concat((named.length ? named : similar(words)).filter(function (item) {
        return main.indexOf(item) < 0 && below.indexOf(item) < 0;
      }));
    }
    items.forEach(function (item) { item.li.hidden = true; });
    main.forEach(function (item) { item.li.hidden = false; list.append(item.li); });
    below.forEach(function (item) { item.li.hidden = false; more.append(item.li); });
    var shown = main.concat(below);
    // the language, state and difficulty are shown unless they are the only one chosen
    [[list, main], [more, below]].forEach(function (part) {
      part[0].classList.toggle('chosen-lang', lang.length === 1 && part[1].every(function (item) { return item.lang === lang[0]; }));
      part[0].classList.toggle('chosen-level', level.length === 1 && part[1].every(function (item) { return item.level === level[0]; }));
      part[0].classList.toggle('no-extras', !part[1].some(function (item) { return item.extra; }));
      part[0].classList.toggle('chosen-state', states.length === 1 && part[1].every(inState));
    });
    more.hidden = below.length === 0;
    rule.hidden = !main.length || !below.length;
    count.textContent = '';
    if (words.length ? named.length : main.length === items.length) {
      count.append(i18n.bind(document.createElement('span'), 'text', 'list.count', { n: shown.length }));
    } else if (!words.length) {
      count.append(i18n.bind(document.createElement('span'), 'text', 'list.countOf', { n: main.length || shown.length, all: items.length }));
    }
    showAll.hidden = words.length > 0 || main.length === items.length;
    empty.hidden = words.length ? named.length > 0 : shown.length > 0;
    try { sessionStorage.setItem('list', address().search); } catch (e) { /* storage unavailable */ }
    return named.length ? shown : [];
  }

  // the songs with the most of the words, short ones aside
  function similar(words) {
    var most = 1;
    var found = [];
    words = words.filter(function (word) { return word.length > 2; });
    items.forEach(function (item) {
      var n = words.filter(function (word) { return item.text.indexOf(word) >= 0; }).length;
      if (n > most) found = [];
      if (n >= most) found.push(item);
      most = Math.max(most, n);
    });
    return found;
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
      if (chosen(name).length) url.searchParams.set(name, chosen(name).join());
      else url.searchParams.delete(name);
    });
    if (chosen('state').join() !== usual) url.searchParams.set('state', chosen('state').join() || ANY);
    else url.searchParams.delete('state');
    return url;
  }

  var CHOICES = [extras.name, 'lang', 'level', 'state'];

  // the choices without the search, for facets.js
  function keep() {
    var params = address().searchParams;
    Array.from(params.keys()).forEach(function (name) { if (CHOICES.indexOf(name) < 0) params.delete(name); });
    window.facets.keep('songs', params.toString());
  }

  function save() {
    history.replaceState(history.state, '', address().href);
  }

  function pick(name, value) {
    window.facets.set(form, name, value.split(','));
  }

  function load() {
    var params = window.facets.start('songs', CHOICES.concat('q'));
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
    keep();
    update();
  });
  showAll.addEventListener('click', function () {
    extras.checked = true;
    ['lang', 'level', 'state'].forEach(function (name) { window.facets.set(form, name, ['']); });
    save();
    keep();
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
    var first = event.key === 'ArrowDown' && document.querySelector('ul.songs:not([hidden]) li:not([hidden]) a');
    if (first) {
      event.preventDefault();
      first.focus();
    }
    if (event.key === 'Escape' && input.value) {
      input.value = '';
      save();
      update();
    }
  });

  load();
  save();
  form.hidden = false;
  update();
  // not on touch screens, where the on-screen keyboard would cover the list, nor when coming back from a song
  var visit = performance.getEntriesByType('navigation')[0];
  if (!(visit && visit.type === 'back_forward') && matchMedia('(pointer: fine)').matches && document.activeElement === document.body) {
    input.focus({ preventScroll: true });
  }
})();
