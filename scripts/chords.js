// Chord diagrams. window.chordDiagram(name, shape) draws one as an SVG, from a shape of
// chord_shapes.json ("x32010 x32010": frets, fingers). On chords.html it shows the
// chords in the order to learn them, with choices and a search; on a song page, the chords of the song. build_site.py writes in the shapes.
(function () {
  'use strict';
  var SHAPES = null /* chord_shapes.json */;
  var NS = 'http://www.w3.org/2000/svg';
  var LETTERS = 'CDEFGAB';
  var PITCH = [0, 2, 4, 5, 7, 9, 11];
  var STRINGS = [4, 9, 2, 7, 11, 4];
  var OTHER = { 'C#': 'Db', 'D#': 'Eb', 'F#': 'Gb', 'G#': 'Ab', 'A#': 'Bb', Db: 'C#', Eb: 'D#', Gb: 'F#', Ab: 'G#', Bb: 'A#' };
  var GAP = 12;
  var FRET = 22;

  function pitch(note) {
    return (PITCH[LETTERS.indexOf(note[0])] + (note[1] === '#' ? 1 : note[1] === 'b' ? 11 : 0)) % 12;
  }

  function parse(name) {
    var m = /^([A-G][#b]?).*?(?:\/([A-G][#b]?))?$/.exec(name);
    return { root: m[1], bass: m[2] };
  }

  function shown(name) {
    if (document.documentElement.getAttribute('data-notation') !== 'german') return name;
    return name.replace(/Bb?/g, function (n) { return n === 'Bb' ? 'B' : 'H'; });
  }

  window.chordDiagram = function (name, shape) {
    var chord = parse(name);
    var frets = shape.split(' ')[0].split('');
    var fingers = shape.split(' ')[1];
    var pressed = frets.filter(function (f) { return f > 0; }).map(Number);
    var last = Math.max.apply(null, pressed);
    var first = last <= 4 ? 1 : Math.min.apply(null, pressed);
    var rows = Math.max(4, last - first + 1);
    var length = rows * FRET;
    var width = 5 * GAP + 40;
    var height = length + 36;
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
    svg.setAttribute('width', width);
    svg.setAttribute('height', height);
    svg.setAttribute('class', 'chord-diagram');
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', shown(name) + ': ' + frets.join(' '));

    // s: string from low E, along: distance from the nut
    function at(s, along) {
      return [20 + s * GAP, 26 + along];
    }

    function add(tag, cls, attributes, text) {
      var el = document.createElementNS(NS, tag);
      el.setAttribute('class', cls);
      Object.keys(attributes).forEach(function (k) { el.setAttribute(k, attributes[k]); });
      if (text) el.textContent = text;
      svg.append(el);
    }

    function line(cls, a, b) {
      add('line', cls, { x1: a[0], y1: a[1], x2: b[0], y2: b[1] });
    }

    function middle(fret) { return (fret - first + .5) * FRET; }

    for (var s = 0; s < 6; s++) line('string', at(s, 0), at(s, length));
    for (var r = 0; r <= rows; r++) {
      line(r === 0 && first === 1 ? 'nut' : 'fret', at(0, r * FRET), at(5, r * FRET));
    }
    if (first > 1) {
      add('text', 'position', { x: 7, y: 26 + FRET / 2 }, String(first));
    }

    // one finger on more strings is a barre
    '1234'.split('').forEach(function (finger) {
      var from = fingers.indexOf(finger);
      var to = fingers.lastIndexOf(finger);
      if (from < to) line('barre', at(from, middle(+frets[from])), at(to, middle(+frets[from])));
    });

    frets.forEach(function (fret, i) {
      var open = !(fret > 0);
      var c = at(i, open ? -13 : middle(+fret));
      if (fret === 'x') {
        line('muted', [c[0] - 3.5, c[1] - 3.5], [c[0] + 3.5, c[1] + 3.5]);
        line('muted', [c[0] - 3.5, c[1] + 3.5], [c[0] + 3.5, c[1] - 3.5]);
        return;
      }
      var p = (STRINGS[i] + +fret) % 12;
      var root = p === pitch(chord.root) ? ' root' : '';
      add('circle', (open ? 'open' : 'dot') + root, { cx: c[0], cy: c[1], r: open ? 4 : 5.7 });
      if (!open) add('text', 'dot-label' + root, { x: c[0], y: c[1] }, fingers[i]);
    });
    return svg;
  };

  // "Ami", "a min" and "am" all find Am
  function fold(text) {
    return text.toLowerCase().replace(/\s+/g, '').replace(/min?/, 'm');
  }

  // the name in both spellings: C#m and Dbm, D/F# and D/Gb
  function spellings(name) {
    var m = /^([A-G][#b]?)(.*?)(?:\/([A-G][#b]?))?$/.exec(name);
    var names = [];
    [m[1], OTHER[m[1]]].forEach(function (root) {
      [m[3], OTHER[m[3]]].forEach(function (bass, i) {
        if (root && (bass || !i)) names.push(root + m[2] + (bass ? '/' + bass : ''));
      });
    });
    return names;
  }

  // the start of the name, or a part after the root: "dim", "7", "/G"
  function matches(name, query) {
    var text = fold(shown(name));
    // "c" doesn't find C#
    if (text.indexOf(query) === 0) return query.length !== 1 || !/[#b]/.test(text[1] || '');
    if (/^[a-h]$/.test(query)) return false;
    var rest = text.slice(shown(parse(name).root).length);
    if (query.indexOf('/') < 0) rest = rest.split('/')[0];
    return rest.indexOf(query) >= 0;
  }

  function item(name, shape, easier) {
    var li = document.createElement('li');
    var title = document.createElement('b');
    title.append(window.chordName(shown(name)));
    li.append(title);
    if (easier) li.append(' ', i18n.bind(document.createElement('small'), 'text', 'diagrams.easier'));
    li.append(window.chordDiagram(name, shape));
    return li;
  }

  // On a song page: the chords of the song, in the order they come, as transpose.js reports them.
  var ALIAS = { 4: 'sus4', add2: 'add9', '-dim': 'dim', '+': 'aug' };
  // rarer types and slash chords without a shape are played as a simpler chord
  var SIMPLER = { m9: 'm7', maj9: 'maj7', '6/9': '6' };
  function find(name) {
    var m = /^([A-G][#b]?)(.*?)(?:\/([A-G][#b]?))?$/.exec(name);
    if (!m) return null;
    var type = ALIAS[m[2]] || m[2];
    function get(type, bass) {
      return spellings(m[1] + type + (bass ? '/' + bass : '')).filter(function (n) { return SHAPES.chords[n]; })[0];
    }
    return get(type, m[3]) || get(type) || (SIMPLER[type] && get(SIMPLER[type])) || null;
  }

  function same(a, b) {
    var x = parse(a);
    var y = parse(b);
    return pitch(x.root) === pitch(y.root) && !x.bass === !y.bass && (!x.bass || pitch(x.bass) === pitch(y.bass));
  }

  // the usual diagram of a chord for the hint bubble (beats.js), or null
  window.chordHint = function (text) {
    var name = text.trim().replace(/\?$/, '');
    var found = find(name);
    if (!found) return null;
    var hint = document.createElement('span');
    hint.className = 'chord-hint';
    if (!same(name, found)) hint.append(i18n.bind(document.createElement('small'), 'text', 'diagrams.playAs', { chord: shown(found) }));
    hint.append(window.chordDiagram(name, SHAPES.chords[found][0]));
    return hint;
  };

  function songChords(names) {
    var box = document.querySelector('.song-chords');
    if (!box) return;
    var list = document.createElement('ul');
    var seen = {};
    names.forEach(function (text) {
      var name = text.trim().replace(/\?$/, '');
      if (!name || seen[name]) return;
      seen[name] = true;
      var found = find(name);
      if (!found) {
        var li = document.createElement('li');
        var title = document.createElement('b');
        title.append(window.chordName(shown(name)));
        li.append(title, ' ', i18n.bind(document.createElement('small'), 'text', 'diagrams.none'));
        list.append(li);
        return;
      }
      SHAPES.chords[found].forEach(function (shape, i) {
        var li = item(name, shape, i > 0);
        if (!same(name, found)) {
          li.querySelector('b').after(' ', i18n.bind(document.createElement('small'), 'text', 'diagrams.playAs', { chord: shown(found) }));
        }
        list.append(li);
      });
    });
    box.replaceChildren(list);
  }
  document.addEventListener('songchords', function (e) { songChords(e.detail); });

  function levelIcon(level) {
    var icon = document.createElement('span');
    icon.className = 'level level-' + level;
    icon.setAttribute('role', 'img');
    i18n.bind(icon, 'aria-label', 'level.' + level);
    return i18n.bind(icon, 'title', 'level.' + level);
  }

  // the kind of a chord, from its name; a slash chord counts without its bass
  function kind(name) {
    var type = name.replace(/^[A-G][#b]?/, '').replace(/\/[A-G][#b]?$/, '');
    if (type === '') return 'major';
    if (type === 'm') return 'minor';
    if (type === '5') return 'power';
    if (/sus/.test(type)) return 'sus';
    if (/dim|aug|b5/.test(type)) return 'dim';
    return /7/.test(type) ? 'seventh' : 'added';
  }

  function chosen(values, level) { return !values.length || values.indexOf(String(level)) >= 0; }

  // "E shape, fret 1"
  function shapeLabel(open, fret) {
    var label = document.createElement('small');
    label.className = 'shape';
    return i18n.bind(label, 'text', 'shape.label', { chord: shown(open), n: fret });
  }

  function lowest(shape) {
    return Math.min.apply(null, shape.split(' ')[0].split('').filter(function (f) { return f !== 'x'; }).map(Number));
  }

  // chords whose other holds are open
  var expanded = {};

  // the diagrams in the order of chord_shapes.json; titles: chord -> the spelling to show;
  // icons: show the level of each hold; levels: only holds of these levels ([] for all)
  function diagrams(names, titles, icons, levels) {
    var list = document.createElement('ul');
    names.forEach(function (name) {
      SHAPES.chords[name].forEach(function (shape, i) {
        var level = SHAPES.levels[name][i];
        if (!chosen(levels, level)) return;
        var li = item(titles[name], shape, i > 0);
        if (icons) li.prepend(levelIcon(level), ' ');
        var family = SHAPES.of[name][i];
        if (family) li.append(shapeLabel(family[0], family[1]));
        list.append(li);
      });
      others(list, titles[name], name, levels);
    });
    return list;
  }

  // a button after the chord's diagrams that opens its other holds, each with its level
  function others(list, title, name, levels) {
    var more = (SHAPES.more[name] || []).filter(function (o) { return chosen(levels, o[1]); });
    if (!more.length || !list.lastChild) return;
    var last = list.lastChild;
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'more-holds';
    var added = more.map(function (o) {
      var li = item(title, o[0], false);
      li.className = 'other-hold';
      li.prepend(levelIcon(o[1]), ' ');
      if (o[2]) li.append(shapeLabel(o[2], lowest(o[0])));
      return li;
    });
    function show() {
      button.setAttribute('aria-expanded', String(!!expanded[name]));
      i18n.bind(button, 'text', expanded[name] ? 'shape.less' : 'shape.more', { n: more.length });
      if (expanded[name]) last.after.apply(last, added);
      else added.forEach(function (li) { li.remove(); });
    }
    button.addEventListener('click', function () {
      expanded[name] = !expanded[name];
      show();
    });
    last.append(button);
    show();
  }

  function moved(shape, by) {
    return shape.split(' ')[0].replace(/\d/g, function (f) { return +f + by; }) + ' ' + shape.split(' ')[1];
  }

  // The chord on a root, as spelled in chord_shapes.json.
  function onRoot(root, type) {
    return Object.keys(SHAPES.chords).filter(function (n) {
      return pitch(parse(n).root) === root && n.replace(/^[A-G][#b]?/, '') === type;
    })[0];
  }

  // One open shape and its movable holds, with a button for each fret that moves them there;
  // roots: at first on one of these pitches, no box when it can't get there.
  function familyBox(open, levels, roots) {
    var holds = SHAPES.shapes[open].filter(function (h) { return chosen(levels, h[1]); });
    if (!holds.length) return null;
    var type = open.replace(/^[A-G][#b]?/, '');
    var box = document.createElement('section');
    box.className = 'family';
    var heading = i18n.bind(document.createElement('h2'), 'text', 'shape.heading', { chord: shown(open) });
    var list = document.createElement('ul');
    var frets = document.createElement('div');
    frets.className = 'frets';
    var highest = Math.max.apply(null, holds.map(function (h) {
      return Math.max.apply(null, h[0].split(' ')[0].replace(/x/g, '').split('').map(Number));
    }));
    function place(fret) {
      var name = onRoot((pitch(parse(open).root) + fret) % 12, type);
      list.replaceChildren(item(open, SHAPES.chords[open][0], false));
      list.firstChild.prepend(levelIcon(SHAPES.levels[open][0]), ' ');
      holds.forEach(function (h) {
        var li = item(name, moved(h[0], fret - 1), false);
        li.prepend(levelIcon(h[1]), ' ');
        list.append(li);
      });
      frets.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', String(+b.value === fret)); });
    }
    // frets are single digits
    for (var fret = 1; fret - 1 + highest <= 9; fret++) {
      var name = onRoot((pitch(parse(open).root) + fret) % 12, type);
      if (!name) continue;
      var button = document.createElement('button');
      button.type = 'button';
      button.value = fret;
      var number = document.createElement('small');
      number.textContent = fret;
      button.append(number, ' ', window.chordName(shown(name)));
      button.addEventListener('click', function () { place(+this.value); });
      frets.append(button);
    }
    var reached = Array.from(frets.children, function (b) { return +b.value; }).filter(function (f) {
      return chosen(roots, (pitch(parse(open).root) + f) % 12);
    });
    if (!reached.length) return null;
    place(reached[0]);
    box.append(heading, frets, list);
    return box;
  }

  document.addEventListener('DOMContentLoaded', function () {
    var form = document.querySelector('.chord-search');
    var sheet = document.querySelector('.chord-sheet');
    if (!form || !sheet) return;
    var input = form.elements.q;
    var empty = document.querySelector('.empty');

    function render() {
      var query = fold(input.value);
      var roots = window.facets.get(form, 'root');
      var kinds = window.facets.get(form, 'kind');
      form.querySelectorAll('.root-name').forEach(function (el) {
        el.dataset.name = el.dataset.name || el.textContent;
        el.textContent = shown(el.dataset.name);
      });
      var byShape = form.elements.shapes.checked;
      var pitches = roots.map(function (r) { return String(pitch(r)); });
      var titles = {};
      var names = Object.keys(SHAPES.chords).filter(function (n) {
        titles[n] = spellings(n).filter(function (name) { return !query || matches(name, query); })[0];
        return titles[n] && (byShape || chosen(pitches, pitch(parse(n).root))) && chosen(kinds, kind(n));
      });
      var show = window.facets.get(form, 'show');
      var learn = window.facets.get(form, 'learn');
      var main = names.filter(function (n) { return SHAPES.levels[n].some(function (level) { return chosen(show, level); }) && chosen(learn, SHAPES.order[n]); });
      // the other chords go below a label, for a search, a root or a kind, or when none is left
      var below = query || roots.length || kinds.length || !main.length ? names.filter(function (n) { return main.indexOf(n) < 0; }) : [];
      sheet.textContent = '';
      if (byShape) {
        // the open chord stands for its shape in the choices
        var boxes = names.concat().sort(function (a, b) { return SHAPES.order[a] - SHAPES.order[b]; }).filter(function (n) {
          return SHAPES.shapes[n] && chosen(learn, SHAPES.order[n]);
        }).map(function (n) { return familyBox(n, show, pitches); }).filter(Boolean);
        sheet.append.apply(sheet, boxes);
        empty.hidden = boxes.length > 0;
        return;
      }
      [1, 2, 3, 4, 5].forEach(function (step) {
        var group = main.filter(function (n) { return SHAPES.order[n] === step; });
        if (!group.length) return;
        var heading = document.createElement('h2');
        heading.append(step + '. ', i18n.bind(document.createElement('span'), 'text', 'learn.' + step));
        sheet.append(heading, diagrams(group, titles, show.length !== 1, show));
      });
      if (below.length) {
        var label = document.createElement('p');
        label.className = 'more';
        sheet.append(i18n.bind(label, 'text', 'diagrams.others'), diagrams(below, titles, true, []));
      }
      empty.hidden = names.length > 0;
    }

    var ALL = 'all';
    // the choices are kept in the address and the browser (facets.js), the search only in the address;
    // address parameter: name of the facet, its value at first (left out of the address)
    var KEPT = { order: ['learn', '1,2'], level: ['show', ALL], root: ['root', ALL], kind: ['kind', ALL] };

    // the choices that differ from those at first
    function choices() {
      var params = new URLSearchParams();
      Object.keys(KEPT).forEach(function (param) {
        var value = window.facets.get(form, KEPT[param][0]).join() || ALL;
        if (value !== KEPT[param][1]) params.set(param, value);
      });
      if (form.elements.shapes.checked) params.set('shapes', '1');
      return params;
    }

    function save() {
      var url = new URL(location.href);
      Object.keys(KEPT).concat('shapes', 'q').forEach(function (param) { url.searchParams.delete(param); });
      choices().forEach(function (value, param) { url.searchParams.set(param, value); });
      if (input.value.trim()) url.searchParams.set('q', input.value.trim());
      history.replaceState(history.state, '', url.href);
    }

    function load() {
      var params = window.facets.start('chords', Object.keys(KEPT).concat('shapes', 'q'));
      input.value = params.get('q') || '';
      form.elements.shapes.checked = params.get('shapes') === '1';
      Object.keys(KEPT).forEach(function (param) {
        var value = params.get(param) || KEPT[param][1];
        window.facets.set(form, KEPT[param][0], value === ALL ? [''] : value.split(','));
      });
      save();
    }

    form.addEventListener('input', function (event) {
      if (event.target !== input) {
        save();
        window.facets.keep('chords', choices().toString());
      }
      render();
    });
    input.addEventListener('change', save);
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      input.blur();
    });
    input.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && input.value) {
        input.value = '';
        save();
        render();
      }
    });
    document.addEventListener('notationchange', render);
    load();
    render();
    form.hidden = false;
  });
})();
