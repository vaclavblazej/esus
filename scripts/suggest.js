// Feedback: a panel at the right of the page (the whole screen on narrow ones), opened from the top bar or
// from any selected text, which is added to it as a part to edit. It opens a prefilled GitHub issue or
// email with the diffs; in a tab a part is the selected lines of the .tab file.
(function () {
  'use strict';
  var REPO = 'https://github.com/vaclavblazej/esus';
  var SITE = 'https://vaclavblazej.github.io/esus/';
  var EMAIL = 'vaclavblazej@gmail.com';
  var GITHUB_MAX = 7000; // GitHub rejects new-issue links over about 8 KB
  var MAIL_MAX = 1800; // some mail apps cut longer mailto links

  // Deferred scripts run in order and this one comes before transpose.js,
  // so these are the lines as written in the file, before any transposition.
  var original = new Map();
  document.querySelectorAll('pre.tab .tab-section[data-line]').forEach(function (section) {
    var written = section.cloneNode(true);
    // the section name may be translated
    written.querySelectorAll('[data-written]').forEach(function (name) { name.textContent = name.dataset.written; });
    var lines = written.textContent.split('\n');
    if (lines[lines.length - 1] === '') lines.pop();
    original.set(section, lines);
  });
  var source = (document.querySelector('main[data-source]') || { dataset: {} }).dataset.source;

  function element(node) {
    return node.nodeType === 1 ? node : node.parentElement;
  }

  function lineAt(section, node, offset) {
    var r = document.createRange();
    r.setStart(section, 0);
    r.setEnd(node, offset);
    return r.toString().split('\n').length - 1;
  }

  function endsLine(section, node, offset) {
    var r = document.createRange();
    r.setStart(section, 0);
    r.setEnd(node, offset);
    return /(^|\n)$/.test(r.toString());
  }

  // file lines covered by the range, or null when it misses the tab
  function fileLines(range) {
    var hit = Array.from(original.keys()).filter(function (s) { return range.intersectsNode(s); });
    if (!hit.length) return null;
    // the [Tablature] block stands before the rest of the tab; a selection over both counts only in the last one
    var block = hit[hit.length - 1].parentNode;
    hit = hit.filter(function (s) { return s.parentNode === block; });
    var first = 0;
    var last = hit.length - 1;
    var from = hit[first].contains(range.startContainer) ? lineAt(hit[first], range.startContainer, range.startOffset) : 0;
    if (from >= original.get(hit[first]).length && first < last) {
      first++;
      from = 0;
    }
    var to;
    if (hit[last].contains(range.endContainer)) {
      to = lineAt(hit[last], range.endContainer, range.endOffset);
      // a selection ending at the start of a line (a triple click) does not include that line
      if (endsLine(hit[last], range.endContainer, range.endOffset) && (last > first || to > from)) to--;
      if (to < 0 && last > first) {
        last--;
        to = original.get(hit[last]).length - 1;
      }
    } else {
      to = original.get(hit[last]).length - 1;
    }
    from = Math.min(from, original.get(hit[first]).length - 1);
    to = Math.max(0, Math.min(to, original.get(hit[last]).length - 1));
    var text = [];
    for (var i = first; i <= last; i++) {
      var lines = original.get(hit[i]);
      text = text.concat(lines.slice(i === first ? from : 0, i === last ? to + 1 : lines.length));
    }
    var start = Number(hit[first].dataset.line) + from;
    return { from: start, to: Math.max(start, Number(hit[last].dataset.line) + to), text: text.join('\n') };
  }

  function capture() {
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount || sel.isCollapsed) return null;
    var text = sel.toString();
    if (!text.trim()) return null;
    var range = sel.getRangeAt(0);
    var where = element(range.commonAncestorContainer);
    if (!where || where.closest('.bar, .suggest, .suggest-pop, input, textarea, select')) return null;
    return { text: text.replace(/\s+$/, ''), lines: fileLines(range), range: range };
  }

  function pageUrl() {
    var css = document.querySelector('link[rel="stylesheet"]');
    var root = css ? new URL('.', css.href).href : '';
    var here = location.href.split('#')[0];
    return root && here.indexOf(root) === 0 ? SITE + here.slice(root.length) : here;
  }

  function fileUrl(lines) {
    var path = source.split('/').map(encodeURIComponent).join('/');
    return REPO + '/blob/main/' + path + (lines ? '#L' + lines.from + (lines.to > lines.from ? '-L' + lines.to : '') : '');
  }

  function lineLabel(lines) {
    return i18n.t(lines.to > lines.from ? 'suggest.lines' : 'suggest.line', lines);
  }

  function splitLines(text) {
    return text === '' ? [] : text.split('\n');
  }

  // line diff: [{op: ' ' | '-' | '+', text}]
  function diffLines(a, b) {
    var p = 0;
    while (p < a.length && p < b.length && a[p] === b[p]) p++;
    var q = 0;
    while (q < a.length - p && q < b.length - p && a[a.length - 1 - q] === b[b.length - 1 - q]) q++;
    var same = function (t) { return { op: ' ', text: t }; };
    return a.slice(0, p).map(same)
      .concat(diffMiddle(a.slice(p, a.length - q), b.slice(p, b.length - q)))
      .concat(a.slice(a.length - q).map(same));
  }

  // longest common subsequence; too big a block becomes a plain replacement
  function diffMiddle(a, b) {
    if (a.length * b.length > 250000) {
      return a.map(function (t) { return { op: '-', text: t }; })
        .concat(b.map(function (t) { return { op: '+', text: t }; }));
    }
    var n = a.length;
    var m = b.length;
    var len = [];
    for (var i = n; i >= 0; i--) {
      len[i] = [];
      for (var j = m; j >= 0; j--) {
        len[i][j] = i === n || j === m ? 0
          : a[i] === b[j] ? len[i + 1][j + 1] + 1 : Math.max(len[i + 1][j], len[i][j + 1]);
      }
    }
    var out = [];
    i = 0;
    j = 0;
    while (i < n || j < m) {
      if (i < n && j < m && a[i] === b[j]) {
        out.push({ op: ' ', text: a[i++] });
        j++;
      } else if (i < n && (j === m || len[i + 1][j] >= len[i][j + 1])) {
        out.push({ op: '-', text: a[i++] });
      } else {
        out.push({ op: '+', text: b[j++] });
      }
    }
    return out;
  }

  // unified diff with `context` unchanged lines around each change; `first` is
  // the file line of the selection's first line (null outside a tab: no hunk headers)
  function unified(ops, first, context) {
    var keep = ops.map(function () { return false; });
    ops.forEach(function (o, k) {
      if (o.op === ' ') return;
      for (var c = Math.max(0, k - context); c <= Math.min(ops.length - 1, k + context); c++) keep[c] = true;
    });
    var out = [];
    var oldLine = first || 1;
    var newLine = first || 1;
    var k = 0;
    while (k < ops.length) {
      if (!keep[k]) {
        if (ops[k].op !== '+') oldLine++;
        if (ops[k].op !== '-') newLine++;
        k++;
        continue;
      }
      var hunk = [];
      var a = oldLine;
      var b = newLine;
      var olds = 0;
      var news = 0;
      for (; k < ops.length && keep[k]; k++) {
        hunk.push(ops[k].op + ops[k].text);
        if (ops[k].op !== '+') { olds++; oldLine++; }
        if (ops[k].op !== '-') { news++; newLine++; }
      }
      if (first === null && out.length) out.push('…');
      if (first !== null) out.push('@@ -' + (olds ? a : a - 1) + ',' + olds + ' +' + (news ? b : b - 1) + ',' + news + ' @@');
      out = out.concat(hunk);
    }
    return out.join('\n');
  }

  // draft: parts, each with now (the selection, sent only when nothing changed) and diff, then suggested
  // (when there are no parts) and note; markdown for GitHub, plain text for email
  function message(draft, markdown) {
    var fence = function (text, lang) { return markdown ? '````' + (lang || '') + '\n' + text + '\n````' : text; };
    var out = [i18n.t('suggest.page') + ' ' + pageUrl()];
    function file(lines) {
      if (!source) return;
      var name = source + (lines ? ', ' + lineLabel(lines) : '');
      out.push(i18n.t('suggest.file') + ' ' + (markdown ? '[' + name + '](' + fileUrl(lines) + ')' : name));
    }
    if (!draft.parts.length) file(null);
    draft.parts.forEach(function (part, i) {
      if (i) out.push('');
      file(part.lines);
      if (part.diff) out.push('', i18n.t('suggest.suggestedChange'), fence(part.diff, 'diff'));
      else if (part.now) out.push('', i18n.t(part.lines ? 'suggest.selectedLines' : 'suggest.selectedText'), fence(part.now));
    });
    if (draft.suggested) out.push('', i18n.t('suggest.suggestion'), fence(draft.suggested));
    if (draft.note) out.push('', draft.note);
    return out.join('\n');
  }

  function shorten(value) {
    var lines = value.replace(/\n…$/, '').split('\n');
    if (lines.length > 1) return lines.slice(0, Math.floor(lines.length * 0.8)).join('\n') + '\n…';
    var chars = Array.from(value.replace(/…$/, ''));
    return chars.length < 20 ? '' : chars.slice(0, Math.floor(chars.length * 0.8)).join('') + '…';
  }

  // Shortens the draft in steps until the link fits: first the selected tab lines ("quote"), which the
  // file link recovers, and other selected text, then the diffs' context, the changes themselves last.
  function fit(make, draft, max) {
    var url = make(draft);
    var cut = [];
    function shrink(kind, object, key) {
      while (url.length > max && object[key]) {
        object[key] = shorten(object[key]);
        if (cut.indexOf(kind) < 0) cut.push(kind);
        url = make(draft);
      }
    }
    draft.parts.forEach(function (part) { shrink(part.lines ? 'quote' : 'text', part, 'now'); });
    draft.parts.forEach(function (part) {
      if (url.length <= max || !part.diff) return;
      part.diff = part.tight;
      url = make(draft);
    });
    shrink('note', draft, 'note');
    draft.parts.forEach(function (part) { shrink('diff', part, 'diff'); });
    shrink('suggested', draft, 'suggested');
    return { url: url, cut: cut };
  }

  var picked = null;
  var pressing = false;
  var timer = null;
  var touch = false;

  var pop = document.createElement('button');
  pop.type = 'button';
  pop.className = 'suggest-pop';
  i18n.bind(pop, 'text', 'suggest.button');
  pop.hidden = true;
  document.body.append(pop);

  var ICON = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">';
  var CROSS = ICON + '<path d="M6 6l12 12M18 6L6 18"/></svg>';

  var panel = document.createElement('aside');
  panel.className = 'suggest';
  panel.id = 'suggest';
  panel.hidden = true;
  panel.setAttribute('aria-labelledby', 'suggest-title');
  panel.innerHTML =
    '<div class="suggest-top"><h2 id="suggest-title" tabindex="-1" data-i18n="suggest.open"></h2>' +
    '<button type="button" class="suggest-close" data-i18n-title="suggest.close" data-i18n-aria-label="suggest.close">' + CROSS + '</button></div>' +
    '<p class="suggest-where suggest-intro"></p>' +
    '<button type="button" class="suggest-pick" data-i18n="suggest.pick"></button>' +
    '<div class="suggest-parts"></div>' +
    '<label for="suggest-note"></label>' +
    '<textarea id="suggest-note" rows="4"></textarea>' +
    '<p class="suggest-cut" role="status" hidden></p>' +
    '<p class="suggest-help" data-i18n="suggest.help"></p>' +
    '<div class="suggest-actions">' +
    '<a class="suggest-email" data-i18n="suggest.email"></a>' +
    '<a class="suggest-github" target="_blank" rel="noopener" data-i18n="suggest.github"></a>' +
    '<button type="button" class="suggest-discard" data-i18n="suggest.discard"></button>' +
    '</div>';
  i18n.translate(panel);
  i18n.translate(document.querySelector('title')); // it stands before i18n.js, so it is still in English
  i18n.bind(panel.querySelector('.suggest-intro'), 'text', 'suggest.intro', { title: document.title });
  document.body.append(panel);
  var title = panel.querySelector('h2');
  var list = panel.querySelector('.suggest-parts');
  var label = panel.querySelector('label');
  var note = panel.querySelector('#suggest-note');
  var github = panel.querySelector('.suggest-github');
  var email = panel.querySelector('.suggest-email');
  var cut = panel.querySelector('.suggest-cut');
  var parts = []; // {lines, now, box, text, changes, diffView}
  var ids = 0;
  var sent = false;

  // one line per span; the gutter number is CSS content, so copying skips it
  function showLines(view, lines, number) {
    view.textContent = '';
    lines.forEach(function (line, k) {
      var span = document.createElement('span');
      var n = number(line, k);
      if (n.cls) span.className = n.cls;
      span.dataset.n = n.label;
      span.textContent = n.text;
      view.append(span);
    });
  }

  function edited(part) { return part.text.value !== part.now; }

  function links() {
    i18n.bind(label, 'text', parts.length ? 'suggest.note' : 'suggest.what');
    var diffs = parts.map(function (part) {
      var first = part.lines ? part.lines.from : null;
      var ops = diffLines(splitLines(part.now), splitLines(part.text.value));
      var changed = ops.some(function (o) { return o.op !== ' '; });
      showDiff(part, ops, first, changed);
      return { now: changed ? '' : part.now, diff: changed ? unified(ops, first, 3) : '', tight: changed ? unified(ops, first, 0) : '' };
    });
    var make = function () {
      var written = note.value.trim();
      return {
        parts: diffs.map(function (d, i) { return { lines: parts[i].lines, now: d.now, diff: d.diff, tight: d.tight }; }),
        suggested: parts.length ? '' : written,
        note: parts.length ? written : ''
      };
    };
    var subject = encodeURIComponent(i18n.t('suggest.issueTitle', { title: document.title }));
    var issue = fit(function (draft) {
      return REPO + '/issues/new?title=' + subject + '&body=' + encodeURIComponent(message(draft, true));
    }, make(), GITHUB_MAX);
    var mail = fit(function (draft) {
      var body = message(draft, false).replace(/\n/g, '\r\n');
      return 'mailto:' + EMAIL + '?subject=' + subject + '&body=' + encodeURIComponent(body);
    }, make(), MAIL_MAX);
    github.href = issue.url;
    email.href = mail.url;
    var lossy = function (cut) { return cut.some(function (kind) { return kind !== 'quote'; }); };
    var shortened = lossy(issue.cut) ? 'suggest.cutBoth' : lossy(mail.cut) ? 'suggest.cutEmail'
      : mail.cut.length ? 'suggest.cutQuote' : '';
    cut.textContent = shortened && i18n.t(shortened);
    cut.hidden = !shortened;
  }

  // the whole selection with its changes, numbered by the file line (new side for added lines)
  function showDiff(part, ops, first, changed) {
    part.changes.hidden = !changed;
    if (!changed) return;
    var oldLine = first || 1;
    var newLine = first || 1;
    var cls = { ' ': '', '-': 'del', '+': 'add' };
    showLines(part.diffView, ops, function (o) {
      var n = o.op === '+' ? newLine : oldLine;
      if (o.op !== '+') oldLine++;
      if (o.op !== '-') newLine++;
      return { cls: cls[o.op], label: first === null ? o.op : n + ' ' + o.op, text: o.text };
    });
    var digits = first === null ? 0 : String(Math.max(oldLine, newLine)).length + 1;
    part.diffView.style.setProperty('--gutter', digits + 2 + 'ch');
  }

  function addPart(selection) {
    var lines = selection.lines;
    var now = lines ? lines.text : selection.text;
    // lines already in the panel are not added again; a part without edits gives way to an overlapping one
    var known = parts.find(function (p) {
      return lines && p.lines ? p.lines.from <= lines.from && p.lines.to >= lines.to : !lines && !p.lines && p.now === now;
    });
    if (known) return known;
    parts.slice().forEach(function (p) {
      if (lines && p.lines && p.lines.from <= lines.to && p.lines.to >= lines.from && !edited(p)) removePart(p);
    });

    var id = 'suggest-text-' + ++ids;
    var box = document.createElement('section');
    box.className = 'suggest-part';
    box.innerHTML =
      '<div class="suggest-top"><p class="suggest-where"></p>' +
      '<button type="button" class="suggest-close" data-i18n-title="suggest.remove" data-i18n-aria-label="suggest.remove">' + CROSS + '</button></div>' +
      '<h3 class="suggest-label" data-i18n="suggest.now"></h3><pre class="suggest-now"></pre>' +
      '<label for="' + id + '" data-i18n="suggest.changeTo"></label>' +
      '<textarea id="' + id + '" class="suggest-text" spellcheck="false" wrap="off"></textarea>' +
      '<div class="suggest-changes" hidden><h3 class="suggest-label" data-i18n="suggest.changes"></h3>' +
      '<pre class="suggest-diff"></pre></div>';
    i18n.translate(box);
    i18n.bind(box.querySelector('.suggest-where'), 'text',
      !lines ? 'suggest.whereText' : lines.to > lines.from ? 'suggest.whereLines' : 'suggest.whereLine',
      lines ? { from: lines.from, to: lines.to } : { title: document.title });
    var part = {
      lines: lines, now: now, box: box,
      text: box.querySelector('textarea'),
      changes: box.querySelector('.suggest-changes'),
      diffView: box.querySelector('.suggest-diff')
    };
    var first = lines ? lines.from : null;
    var nowView = box.querySelector('.suggest-now');
    showLines(nowView, splitLines(now), function (line, k) {
      return { label: first === null ? '' : String(first + k), text: line };
    });
    // the same gutter on the edit box keeps the chords in the same columns
    box.style.setProperty('--gutter', first === null ? '0ch' : String(first + splitLines(now).length).length + 1 + 'ch');
    part.text.value = now;
    part.text.rows = Math.min(12, Math.max(3, now.split('\n').length + 1));
    part.text.addEventListener('input', links);
    part.text.addEventListener('scroll', function () { nowView.scrollLeft = part.text.scrollLeft; });
    box.querySelector('.suggest-close').addEventListener('click', function () {
      removePart(part);
      links();
      note.focus();
    });
    parts.push(part);
    // in the order of the file
    parts.sort(function (a, b) { return (a.lines ? a.lines.from : Infinity) - (b.lines ? b.lines.from : Infinity) || 0; });
    parts.forEach(function (p, i) { if (list.children[i] !== p.box) list.insertBefore(p.box, list.children[i] || null); });
    return part;
  }

  function removePart(part) {
    parts.splice(parts.indexOf(part), 1);
    part.box.remove();
  }

  function clear() {
    parts.slice().forEach(removePart);
    note.value = '';
    sent = false;
  }

  // On narrow screens the panel covers the page and Back closes it, so it has a history entry
  // (not in the frame of overlay.js, where Back closes the frame).
  var root = document.documentElement;
  var narrow = window.matchMedia('(max-width: 55.99rem)');
  var embedded = root.classList.contains('embedded');

  var entered = false; // the open panel has a history entry

  function inHistory() { return !embedded && !!(history.state && history.state.suggest); }

  function show(visible) {
    var focused = panel.contains(document.activeElement);
    panel.hidden = !visible;
    entered = visible && inHistory();
    root.classList.toggle('has-suggest', visible);
    if (toggle) toggle.setAttribute('aria-expanded', String(visible));
    cover();
    if (!visible && focused && toggle) toggle.focus({ preventScroll: true });
  }

  // the page cannot be used below the panel that covers it
  function cover() {
    window.coverPage();
    var covered = !panel.hidden && narrow.matches;
    var bar = document.querySelector('.bar');
    if (bar) bar.inert = covered;
    if (!covered) return;
    Array.prototype.forEach.call(document.body.children, function (el) {
      if (el !== panel) el.inert = true;
    });
  }

  function open(selection) {
    hide();
    if (sent) clear();
    var part = selection && addPart(selection);
    links();
    if (panel.hidden) {
      if (narrow.matches && !embedded && !inHistory()) history.pushState({ suggest: true }, '');
      show(true);
    }
    if (part) {
      window.getSelection().removeAllRanges();
      part.text.focus({ preventScroll: true });
      part.text.setSelectionRange(0, 0);
      panel.scrollTop = part.box.offsetTop - 8;
    } else {
      // on a phone the keyboard would hide the panel's text
      (narrow.matches ? title : note).focus({ preventScroll: true });
      panel.scrollTop = 0;
    }
  }

  function close() {
    if (inHistory()) history.back(); // popstate hides it
    else show(false);
  }

  function hide() {
    pop.hidden = true;
  }

  function place(range) {
    var rects = range.getClientRects();
    var r = rects.length ? rects[rects.length - 1] : range.getBoundingClientRect();
    pop.hidden = false;
    var width = pop.offsetWidth;
    var left = Math.min(Math.max(8, r.right - width), document.documentElement.clientWidth - width - 8);
    pop.style.left = left + window.scrollX + 'px';
    // below the selection, clear of the handles touch screens draw there
    pop.style.top = r.bottom + window.scrollY + (touch ? 32 : 8) + 'px';
  }

  function update() {
    var c = capture();
    if (c) {
      picked = c;
      place(c.range);
    } else if (!pressing) {
      hide();
    }
  }

  document.addEventListener('pointerdown', function (e) {
    touch = e.pointerType !== 'mouse';
  }, true);
  document.addEventListener('selectionchange', function () {
    clearTimeout(timer);
    timer = setTimeout(update, 200);
  });
  // a tap on the button may clear the selection before the click arrives
  pop.addEventListener('pointerdown', function () { pressing = true; });
  pop.addEventListener('mousedown', function (e) { e.preventDefault(); });
  pop.addEventListener('click', function () {
    pressing = false;
    open(picked);
  });
  document.addEventListener('pointerup', function (e) {
    if (e.target !== pop) pressing = false;
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' || e.repeat) return;
    if (!pop.hidden) {
      hide();
      return;
    }
    if (panel.hidden || panel.inert || !(panel.contains(e.target) || e.target === document.body) ||
        document.querySelector('.menu-list:not([hidden])')) return;
    e.stopImmediatePropagation(); // overlay.js would close the frame
    close();
  }, true);
  document.addEventListener('scroll', function (e) {
    if (e.target !== document) hide();
  }, true);
  // mobile browsers resize while the address bar slides away during a scroll
  window.addEventListener('resize', function () {
    if (!pop.hidden) update();
  });

  note.addEventListener('input', links);
  document.addEventListener('langchange', links);
  narrow.addEventListener('change', cover);
  panel.querySelector('.suggest-top .suggest-close').addEventListener('click', close);
  panel.querySelector('.suggest-pick').addEventListener('click', close);
  panel.querySelector('.suggest-discard').addEventListener('click', function () {
    clear();
    close();
  });
  // the email link stays open: without a mail app the click does nothing visible
  github.addEventListener('click', function () {
    sent = true;
    setTimeout(close, 0);
  });
  window.addEventListener('popstate', function () {
    if (inHistory() && panel.hidden) open(null);
    else if (!inHistory() && entered && !window.openOver()) show(false);
  });

  // the button in the top bar
  function press() {
    if (panel.hidden) open(null);
    else close();
  }
  window.toggleFeedback = press;
  // the link on the About page; without scripts it leads to GitHub
  var link = document.querySelector('.open-feedback');
  if (link) link.addEventListener('click', function (event) {
    event.preventDefault();
    event.stopPropagation(); // overlay.js follows links
    open(null);
  });
  var toggle = null;
  var tools = document.querySelector('.bar .tools');
  if (tools) {
    toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'suggest-toggle';
    toggle.setAttribute('aria-controls', 'suggest');
    toggle.setAttribute('aria-expanded', 'false');
    toggle.innerHTML = ICON + '<path d="M4 4h16v12H10l-5 4v-4H4zM8 8.5h8M8 12h5"/></svg>';
    toggle.append(i18n.bind(document.createElement('span'), 'text', 'suggest.open'));
    i18n.bind(toggle, 'aria-label', 'suggest.open');
    i18n.bind(toggle, 'title', 'suggest.openTitle');
    toggle.addEventListener('click', function () {
      var over = window.openOver();
      if (!over) {
        press();
      } else if (over === 'settings') {
        window.addEventListener('popstate', function () { open(null); }, { once: true });
        history.back();
      } else {
        // the page shown over the song (overlay.js) has its own panel
        var frame = document.querySelector('.overlay iframe');
        if (frame && frame.contentWindow.toggleFeedback) frame.contentWindow.toggleFeedback();
      }
    });
    tools.prepend(toggle);
  }

  if (inHistory()) open(null);
})();
