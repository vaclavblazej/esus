// The beat of a song (How to play): each section as bars, every chord as wide as it lasts.
// Reads the tab, so the chords follow transpose.js. Sections with the same chords share one table.
(function () {
  'use strict';
  var box = document.querySelector('.song-bars');
  if (!box) return;
  var HALF_BEATS = { '.': 4, ';': 6, "'": 2, '"': 1 };
  // parts of a half beat, so that every chord in a tuplet ("4/3" half beats) has a whole length
  var UNIT = Array.from(document.querySelectorAll('pre [data-length]')).reduce(function (unit, node) {
    var parts = +(node.dataset.length.split('/')[1] || 1);
    var a = unit;
    for (var b = parts, rest; b; b = rest) {
      rest = a % b;
      a = b;
    }
    return unit / a * parts;
  }, 1);
  var BEATS = parseInt(box.dataset.beats, 10);
  var BAR = BEATS * 2 * UNIT; // in UNITs of a half beat, like all lengths here
  var ROW = BEATS > 4 ? 2 : 4; // bars in a row

  // the lines of a section: { chords: [{ name, rest, size }], times }
  function readLines(section) {
    var lines = [[{ chords: [], times: 1 }]]; // each as parts, which end with a count
    function part() {
      var line = lines[lines.length - 1];
      return line[line.length - 1];
    }
    var last = null;
    var lastChord = null;
    var fixed = false; // in a tuplet, whose suffixes only give the ratios
    var walker = document.createTreeWalker(section, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      var text = walker.currentNode.textContent;
      var kind = walker.currentNode.parentNode.classList;
      if (walker.currentNode.parentNode.closest('b')) continue;
      var chord = walker.currentNode.parentNode.closest('.chord, .skipped-chord');
      if (chord && chord === lastChord) {
        // the raised part of its name, or the bass after it
        if (last) last.name += text;
        continue;
      }
      lastChord = chord;
      if (kind.contains('chord') || kind.contains('rest')) {
        var node = chord || walker.currentNode.parentNode;
        var parts = node.dataset.length && node.dataset.length.split('/');
        last = { name: text, rest: kind.contains('rest'), size: parts ? parts[0] * UNIT / (parts[1] || 1) : BAR };
        fixed = !!parts;
        if (part().chords.length && part().times > 1) lines[lines.length - 1].push({ chords: [], times: 1 });
        part().chords.push(last);
      } else if (kind.contains('dur')) {
        if (last && !fixed) last.size = UNIT * Array.from(text).reduce(function (sum, c) { return sum + HALF_BEATS[c]; }, 0);
      } else if (kind.contains('skipped-chord')) {
        last = null;
      } else {
        text.split('\n').forEach(function (words, i) {
          if (i) lines.push([{ chords: [], times: 1 }]);
          var times = /\[(\d+)x\]/.exec(words);
          if (times) part().times = +times[1];
        });
      }
    }
    lines = singTwice(lines, section.textContent.split('\n'));
    // a lone "-" is a line without chords, not a bar of rest
    return lines.filter(function (line, i) {
      return line.some(function (p) { return p.chords.some(function (c) { return !c.rest; }); }) || (i === 0 && line[0].times > 1);
    }).flatMap(splitCounts);
  }

  // the chord lines over each [: ... :] written out as many times as it is sung
  function singTwice(lines, texts) {
    function sounds(line) { return line && line.some(function (p) { return p.chords.length; }); }
    var out = [];
    for (var i = 0; i < lines.length; i++) {
      var start = i;
      // the passage starts in the lyrics below its first chords
      if (sounds(lines[i]) && !/\[:/.test(texts[i]) && !sounds(lines[i + 1])) start = i + 1;
      var end = start;
      while (end < texts.length && !/:\]/.test(texts[end])) end++;
      if (!sounds(lines[i]) || !/\[:/.test(texts[start] || '') || end === texts.length) {
        out.push(lines[i]);
        continue;
      }
      var passage = lines.slice(i, end + 1).filter(sounds);
      var count = /:\]\s*\[(\d+)x\]/.exec(texts[end]);
      var times = count ? +count[1] : 2;
      if (passage.length === 1 && passage[0].length === 1) {
        passage[0][0].times *= times;
        times = 1;
      }
      while (times--) out = out.concat(passage);
      i = end;
    }
    return out;
  }

  // the parts of a line as lines of their own, or written out in one when a repeated part is not whole bars
  function splitCounts(parts) {
    var start = 0;
    var whole = parts.every(function (p) {
      var size = length(p.chords);
      var fits = p.times === 1 || (start % BAR === 0 && size % BAR === 0);
      start += size * p.times;
      return fits;
    });
    if (whole || parts.length === 1) return parts;
    var chords = [];
    parts.forEach(function (p) {
      for (var i = 0; i < p.times; i++) chords = chords.concat(p.chords);
    });
    return [{ chords: chords, times: 1 }];
  }

  function length(chords) {
    return chords.reduce(function (sum, c) { return sum + c.size; }, 0);
  }

  // chords cut into bars; the rest of a chord that goes over the bar line is tied
  function cut(chords) {
    var bars = [];
    var room = 0;
    chords.forEach(function (c) {
      for (var left = c.size, tied = false; left; tied = true) {
        if (!room) {
          bars.push([]);
          room = BAR;
        }
        var size = Math.min(left, room);
        bars[bars.length - 1].push({ name: c.name, rest: c.rest, size: size, tied: tied });
        left -= size;
        room -= size;
      }
    });
    return bars;
  }

  function chunk(bars) {
    var rows = [];
    for (var i = 0; i < bars.length; i += ROW) rows.push(bars.slice(i, i + ROW));
    return rows;
  }

  // rows of bars; short lines share a row, and a bar can go on in the next line
  function toRows(lines) {
    var rows = [];
    var open = [];
    for (var i = 0; i < lines.length; i++) {
      var chords = lines[i].chords;
      var next = lines[i + 1];
      if (length(chords) % BAR && next && length(next.chords) % BAR && (length(chords) + length(next.chords)) % BAR === 0) {
        chords = chords.concat(next.chords);
        i++;
      }
      var bars = cut(chords);
      if (open.length + bars.length > ROW) {
        rows = rows.concat(chunk(open));
        open = [];
      }
      open = open.concat(bars);
    }
    return rows.concat(chunk(open));
  }

  // repeated rows as blocks: { rows, times }
  function fold(rows) {
    var keys = rows.map(function (row) { return JSON.stringify(row); });
    var blocks = [];
    for (var i = 0; i < rows.length;) {
      var best = { size: 1, times: 1 };
      for (var size = 1; i + 2 * size <= rows.length; size++) {
        var same = 0;
        while (i + size + same < rows.length && keys[i + same] === keys[i + size + same]) same++;
        var times = 1 + Math.floor(same / size);
        if ((times - 1) * size > (best.times - 1) * best.size) best = { size: size, times: times };
      }
      blocks.push({ rows: rows.slice(i, i + best.size), times: best.times });
      i += best.size * best.times;
    }
    return blocks;
  }

  // a repeated row that is itself one half twice counts the halves: 4x -> 8x
  function halve(block) {
    var row = block.rows[0];
    var half = row.length / 2;
    if (block.times === 1 || block.rows.length > 1 || half < 2 || half % 1) return block;
    if (JSON.stringify(row.slice(0, half)) !== JSON.stringify(row.slice(half))) return block;
    return { rows: [row.slice(0, half)], times: block.times * 2 };
  }

  function toBlocks(lines) {
    var all = 1;
    if (!lines[0].chords.length) all = lines.shift().times;
    var blocks = [];
    var plain = [];
    function flush() {
      blocks = blocks.concat(fold(toRows(plain)));
      plain = [];
    }
    lines.forEach(function (line) {
      if (line.times === 1) {
        plain.push(line);
        return;
      }
      flush();
      blocks.push({ rows: toRows([line]), times: line.times });
    });
    flush();
    blocks = blocks.map(halve).reduce(function (joined, block) {
      var before = joined[joined.length - 1];
      if (before && JSON.stringify(before.rows) === JSON.stringify(block.rows)) before.times += block.times;
      else joined.push(block);
      return joined;
    }, []);
    if (all > 1) {
      if (blocks.length === 1) blocks[0].times *= all;
      else blocks.all = all;
    }
    return blocks;
  }

  // "Verse 1", "Verse 2" -> "Verse 1, 2"
  function title(names) {
    var word = '';
    return names.filter(function (n, i) { return names.indexOf(n) === i; }).map(function (n) {
      var m = /^(.*\D) (\d+)$/.exec(n);
      var short = m && m[1] === word ? m[2] : n;
      word = m ? m[1] : '';
      return short;
    }).join(', ');
  }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  }

  function drawBar(bar) {
    var size = length(bar);
    var node = el('span', 'song-bar');
    node.style.setProperty('--size', size);
    bar.forEach(function (c) {
      var chord = el('span', 'bar-chord' + (c.rest ? ' silent' : '') + (c.tied ? ' tied' : '') + (c.size <= UNIT ? ' short' : ''), c.rest ? '–' : '');
      if (!c.rest) chord.append(c.tied ? '(' : '', window.chordName(c.name), c.tied ? ')' : '');
      chord.style.gridColumn = 'span ' + c.size;
      node.append(chord);
    });
    for (var beat = 1; beat <= Math.ceil(size / (2 * UNIT)); beat++) {
      var count = el('span', 'bar-beat', String(beat));
      count.setAttribute('aria-hidden', 'true');
      count.style.gridColumn = 'span ' + 2 * UNIT;
      node.append(count);
    }
    return node;
  }

  function draw() {
    var parts = [];
    document.querySelectorAll('pre .tab-section').forEach(function (section) {
      var label = section.querySelector('b');
      var name = label ? label.textContent.replace(/^\[|\]$/g, '') : '';
      if (/^repeat /.test(name)) return;
      var lines = readLines(section);
      if (!lines.some(function (line) { return line.chords.length; })) return;
      var blocks = toBlocks(lines);
      var key = JSON.stringify([blocks, blocks.all]);
      var known = parts.filter(function (p) { return p.key === key; })[0];
      var kind = ['chorus', 'verse'].filter(function (k) { return section.classList.contains(k); })[0] || '';
      if (known) {
        known.names.push(name);
        if (known.kind !== kind) known.kind = ''; // shared by a verse and a chorus: no color
      } else {
        parts.push({ key: key, names: [name], blocks: blocks, kind: kind });
      }
    });
    box.replaceChildren.apply(box, parts.map(function (part) {
      var node = el('section', part.kind);
      var heading = el('b', 'bars-title', title(part.names));
      if (part.blocks.all) heading.append(el('span', 'bars-times', ' ' + part.blocks.all + '×'));
      node.append(heading);
      part.blocks.forEach(function (block) {
        var group = el('div', 'bars-block' + (block.times > 1 ? ' again' : ''));
        var rows = el('div', 'bars-rows');
        block.rows.forEach(function (row) {
          var line = el('div', 'bars-row');
          line.append.apply(line, row.map(drawBar));
          rows.append(line);
        });
        group.append(rows);
        if (block.times > 1) group.append(el('span', 'bars-times', block.times + '×'));
        node.append(group);
      });
      return node;
    }));
  }

  box.style.setProperty('--bar', BAR);
  box.style.setProperty('--row', ROW);
  document.addEventListener('songchords', draw);
  document.addEventListener('langchange', draw); // the section names
  draw();
})();
