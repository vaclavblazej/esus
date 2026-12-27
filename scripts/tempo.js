// Tempo page: tap a key or the pad to measure the tempo, and a metronome to play it.
(function () {
  'use strict';
  var RESET = 2500; // ms without a tap that starts a new measurement
  var BOUNCE = 120; // ms, closer taps are one tap
  var CHANGE = 4; // steady gaps in a new tempo that start a new measurement
  var NOISE = 20; // ms, how far off a usual tap is
  var OUTLIER = 60; // ms, taps closer to the beat than this always count
  var SHOWN = 32; // beats in the plot
  var MIN = 20;
  var MAX = 400;
  var page = document.querySelector('.tempo-page');
  if (!page) return;
  var pad = page.querySelector('.tap-pad');
  var shown = page.querySelector('.tap-bpm');
  var error = page.querySelector('.tap-error');
  var count = page.querySelector('.tap-count');
  var steady = page.querySelector('.tap-steady');
  var plot = page.querySelector('.tap-plot');
  var scales = page.querySelectorAll('.tap-scale');
  var bpmInput = page.querySelector('input[name="bpm"]');
  var start = page.querySelector('.metronome-start');
  var dots = page.querySelector('.beat-dots');
  var taps = []; // one tap per beat: { time, beat, outlier }
  var extra = []; // taps too soon after another one
  var times = []; // the last taps, also those not counted
  var fit = null; // the line through the taps
  var result = null; // the last measured { bpm, error }, kept until the second tap of a new measurement
  var factor = 1; // set by the ½× and 2× buttons

  // least squares line: time = first + period * beat
  function fitLine(points) {
    var n = points.length;
    if (n < 2) return null;
    var origin = points[0].time;
    var meanBeat = 0;
    var meanTime = 0;
    points.forEach(function (p) {
      meanBeat += p.beat / n;
      meanTime += (p.time - origin) / n;
    });
    var spread = 0;
    var product = 0;
    points.forEach(function (p) {
      spread += (p.beat - meanBeat) * (p.beat - meanBeat);
      product += (p.beat - meanBeat) * (p.time - origin - meanTime);
    });
    var line = { period: product / spread };
    line.first = origin + meanTime - line.period * meanBeat;
    var squares = 0;
    points.forEach(function (p) { squares += Math.pow(p.time - line.first - line.period * p.beat, 2); });
    // NOISE counts as two more taps, so a few lucky taps don't look exact
    line.error = 2 * Math.sqrt((squares + 2 * NOISE * NOISE) / n / spread);
    return line;
  }

  function median(values) {
    var sorted = values.slice().sort(function (a, b) { return a - b; });
    var half = sorted.length >> 1;
    return sorted.length % 2 ? sorted[half] : (sorted[half - 1] + sorted[half]) / 2;
  }

  // Marks the taps far from the others; medians, unlike the fitted line, are not pulled by them.
  function markOutliers() {
    if (taps.length < 5) return;
    var slopes = [];
    taps.forEach(function (p, i) {
      taps.slice(i + 1).forEach(function (q) { slopes.push((q.time - p.time) / (q.beat - p.beat)); });
    });
    var period = median(slopes);
    var starts = taps.map(function (p) { return p.time - period * p.beat; });
    var first = median(starts);
    var off = starts.map(function (s) { return Math.abs(s - first); });
    var limit = Math.max(OUTLIER, 4.5 * median(off)); // 3 standard deviations
    taps.forEach(function (p, i) { p.outlier = off[i] > limit; });
  }

  // the last taps are steady, but in another tempo than the line
  function changed() {
    if (!fit || times.length <= CHANGE) return false;
    var last = times.slice(-CHANGE - 1);
    var mean = (last[CHANGE] - last[0]) / CHANGE;
    var even = last.every(function (time, i) {
      return !i || Math.abs(time - last[i - 1] - mean) < 0.12 * mean;
    });
    return even && Math.abs(mean - fit.period) > Math.max(0.06 * fit.period, 28);
  }

  function tempo() {
    return result ? result.bpm * factor : 0;
  }

  function tenths(value) {
    return value.toLocaleString(i18n.lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  }

  function showTaps() {
    var bpm = tempo();
    var off = fit && taps.length > 3 ? result.error * factor : 0;
    shown.textContent = bpm ? tenths(bpm) : '0';
    error.textContent = off ? '± ' + tenths(Math.max(0.1, off)) : '';
    var done = taps.length >= 8 && off > 0 && off <= 1;
    pad.classList.toggle('is-steady', done);
    steady.classList.toggle('on', done);
    i18n.bind(count, 'text', 'tempo.taps', { n: taps.length });
    Array.prototype.forEach.call(scales, function (b) {
      var next = bpm * Number(b.value);
      b.disabled = !bpm || next < MIN || next > MAX;
    });
    drawPlot();
  }

  // the taps in time: the line is the steady beat, a dot above it came late, one below it early
  function drawPlot() {
    var width = 320;
    var middle = 75;
    var svg = '';
    var last = taps.length ? taps[taps.length - 1].beat : 0;
    var from = Math.max(0, last - SHOWN + 1);
    var step = (width - 24) / Math.max(8, last - from);
    var seen = taps.filter(function (p) { return p.beat >= from; });
    function late(p) { return fit ? p.time - fit.first - fit.period * p.beat : 0; }
    var scale = 60 / Math.max.apply(null, [60].concat(seen.map(function (p) { return p.outlier ? 0 : Math.abs(late(p)); })));
    var counted = {};
    function x(beat) { return (12 + (beat - from) * step).toFixed(1); }
    seen.forEach(function (p) { counted[p.beat] = true; });
    svg += '<line class="fit" x1="0" x2="' + width + '" y1="' + middle + '" y2="' + middle + '"/>';
    for (var beat = from; taps.length && beat <= last; beat++) {
      svg += counted[beat] ? '' : '<circle class="missed" cx="' + x(beat) + '" cy="' + middle + '" r="2.5"/>';
    }
    function dot(p, at, outlier) {
      var y = (middle - Math.max(-69, Math.min(69, late(p) * scale))).toFixed(1); // outliers stop at the edge
      svg += '<line class="off" x1="' + x(at) + '" x2="' + x(at) + '" y1="' + middle + '" y2="' + y + '"/>' +
        '<circle class="tapped' + (outlier ? ' outlier' : '') + '" cx="' + x(at) + '" cy="' + y + '" r="4"/>';
    }
    seen.forEach(function (p) { dot(p, p.beat, p.outlier); });
    extra.forEach(function (p) {
      if (fit && p.beat >= from) dot(p, p.beat + late(p) / fit.period, true);
    });
    plot.innerHTML = svg;
  }

  function measure() {
    var fresh = !fit;
    markOutliers();
    fit = fitLine(taps.filter(function (p) { return !p.outlier; }));
    if (!fit) return;
    if (fresh) factor = 1;
    var bpm = 60000 / fit.period;
    result = { bpm: bpm, error: bpm * fit.error / fit.period };
  }

  function tap(time) {
    if (times.length && time - times[times.length - 1] > RESET) clear();
    times.push(time);
    times = times.slice(-CHANGE - 1);
    if (changed()) {
      fit = null;
      extra = [];
      taps = times.map(function (t, i) { return { time: t, beat: i }; });
    } else {
      var last = taps[taps.length - 1];
      var gap = last ? time - last.time : 0;
      var known = taps.length > 2;
      if (!last) taps.push({ time: time, beat: 0 });
      else if (gap >= (known ? Math.max(BOUNCE, 0.4 * fit.period) : BOUNCE)) {
        // a gap of two beats is a missed tap
        taps.push({ time: time, beat: last.beat + (known ? Math.max(1, Math.round(gap / fit.period)) : 1) });
      } else extra.push({ time: time, beat: last.beat });
    }
    measure();
    showTaps();
    pad.classList.remove('hit');
    void pad.offsetWidth; // restart the flash
    pad.classList.add('hit');
  }

  document.addEventListener('langchange', showTaps); // the decimal comma

  function clear() {
    taps = [];
    extra = [];
    times = [];
    fit = null;
  }

  function reset() {
    clear();
    result = null;
    showTaps();
  }

  Array.prototype.forEach.call(scales, function (b) {
    b.addEventListener('click', function () {
      factor *= Number(b.value);
      showTaps();
    });
  });

  pad.addEventListener('pointerdown', function (event) {
    if (event.button === 0) tap(event.timeStamp);
  });
  document.addEventListener('keydown', function (event) {
    var target = event.target;
    if (event.repeat || event.metaKey || event.ctrlKey || event.altKey) return;
    if (/^(Tab|Escape|Shift|Control|Alt|Meta|AltGraph|CapsLock)$/.test(event.key)) return;
    if (target.closest('.bar, .suggest, input, select, textarea')) return;
    // space and enter press a focused button, except the pad
    if (target !== pad && target.closest('button, a, summary') && /^( |Enter)$/.test(event.key)) return;
    event.preventDefault();
    tap(event.timeStamp);
  });
  page.querySelector('.tap-reset').addEventListener('click', reset);

  var metronome = new window.Metronome(function (tick) {
    Array.prototype.forEach.call(dots.querySelectorAll('.dot'), function (dot, i) {
      dot.classList.toggle('on', !!tick && tick.step === i);
    });
  });

  function drawDots() {
    dots.textContent = '';
    for (var i = 0; i < metronome.beats; i++) {
      var beat = document.createElement('span');
      beat.className = 'beat';
      for (var j = 0; j < metronome.sub; j++) {
        var dot = document.createElement('span');
        dot.className = 'dot' + (j ? ' small' : metronome.groups.indexOf(i) >= 0 ? ' accent' : '');
        beat.append(dot);
      }
      dots.append(beat);
    }
  }

  function setBpm(value) {
    var bpm = Math.max(MIN, Math.min(MAX, Math.round(Number(value) || metronome.bpm)));
    metronome.bpm = bpm;
    bpmInput.value = String(bpm);
  }

  function pick(group, value) {
    Array.prototype.forEach.call(group.querySelectorAll('button'), function (b) {
      b.setAttribute('aria-pressed', String(b.value === value));
    });
  }

  var timeGroup = page.querySelector('.time-choice');
  var subGroup = page.querySelector('.sub-choice');

  function setTime(time) {
    if (!timeGroup.querySelector('button[value="' + time + '"]')) time = '4/4';
    metronome.setTime(time);
    pick(timeGroup, time);
    drawDots();
  }

  timeGroup.addEventListener('click', function (event) {
    var b = event.target.closest('button');
    if (b) setTime(b.value);
  });
  subGroup.addEventListener('click', function (event) {
    var b = event.target.closest('button');
    if (!b) return;
    metronome.sub = Number(b.value);
    pick(subGroup, b.value);
    drawDots();
  });
  bpmInput.addEventListener('change', function () { setBpm(bpmInput.value); });

  function showStart() {
    start.setAttribute('aria-pressed', String(metronome.playing));
    i18n.bind(start, 'text', metronome.playing ? 'tempo.stop' : 'tempo.start');
  }
  start.addEventListener('click', function () {
    metronome.toggle();
    showStart();
  });

  // a link can set the metronome: tempo.html?bpm=120&time=3/4
  var params = new URLSearchParams(location.search);
  setBpm(params.get('bpm') || 120);
  setTime(params.get('time') || '4/4');
  pick(subGroup, '1');
  showTaps();
  showStart();
  page.hidden = false;
})();
