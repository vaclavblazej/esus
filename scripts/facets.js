// The choices built by facet() in build_site.py: facets.get() reads the chosen values ([] for all), facets.set() picks them,
// facets.keep() saves the choices of a page in the browser and facets.start() reads them from the address or, for 2 hours since the last use, from there.
(function () {
  'use strict';
  function inputs(group) { return Array.from(group.querySelectorAll('input')); }
  function all(group) { return group.querySelector('.all input'); }

  // implied: only the last one was picked, the lower ones came with it
  function choose(group, chosen, implied) {
    if (!chosen.length || chosen.length === inputs(group).length - 1) chosen = [all(group)];
    inputs(group).forEach(function (input) {
      input.checked = false;
      input.closest('label').classList.toggle('implied', !!implied && chosen.length > 1 && chosen.slice(0, -1).indexOf(input) >= 0);
      input.type = chosen.length > 1 ? 'checkbox' : 'radio';
    });
    chosen.forEach(function (input) { input.checked = true; });
  }

  function group(form, name) { return form.querySelector('input[name=' + name + ']').closest('fieldset'); }

  var KEEP = 2 * 60 * 60 * 1000;

  // choices: as in the address ("lang=czech&level=1"), empty when all are as at first
  function keep(page, choices) {
    try {
      if (choices) localStorage.setItem('facets:' + page, JSON.stringify({ at: Date.now(), choices: choices }));
      else localStorage.removeItem('facets:' + page);
    } catch (e) { /* storage unavailable */ }
  }

  // the choices to start with: those of the address, or else the kept ones; names: the parameters of the page
  function start(page, names) {
    var params = new URLSearchParams(location.search);
    if (names.some(function (name) { return params.has(name); })) return params;
    try {
      var kept = JSON.parse(localStorage.getItem('facets:' + page));
      if (kept && Date.now() - kept.at < KEEP) {
        keep(page, kept.choices);
        return new URLSearchParams(kept.choices);
      }
    } catch (e) { /* storage unavailable */ }
    return params;
  }

  window.facets = {
    keep: keep,
    start: start,
    get: function (form, name) {
      var g = group(form, name);
      return all(g).checked ? [] : inputs(g).filter(function (i) { return i.checked; }).map(function (i) { return i.value; });
    },
    set: function (form, name, values) {
      var g = group(form, name);
      var chosen = inputs(g).filter(function (i) { return values.indexOf(i.value) >= 0; });
      var usual = inputs(g).filter(function (i) { return i.defaultChecked; })[0];
      if (!chosen.length) chosen = usual !== all(g) && g.matches('[data-ordered]') ? upTo(g, usual, []) : [usual];
      choose(g, chosen, g.matches('[data-ordered]') && upTo(g, chosen[chosen.length - 1], []).length === chosen.length);
    }
  };

  function options(g) { return inputs(g).filter(function (i) { return i !== all(g); }); }

  // in an ordered group an option also takes those before it; chosen again, it stays alone
  function upTo(g, input, before) {
    var lower = options(g).slice(0, options(g).indexOf(input) + 1);
    return before.length === lower.length && lower.every(function (i) { return before.indexOf(i) >= 0; }) ? [input] : lower;
  }

  document.addEventListener('click', function (event) {
    var label = event.target.closest('.facets .options label');
    var toggle = event.ctrlKey || event.metaKey;
    // the keyboard clicks the input itself, handled below
    var ordered = label && label.closest('[data-ordered]');
    if (!label || event.target.matches('input') || !toggle && !ordered) return;
    event.preventDefault();
    var g = label.closest('fieldset');
    var input = label.querySelector('input');
    var whole = all(g).checked;
    var before = options(g).filter(function (i) { return whole || i.checked; });
    if (!toggle) choose(g, upTo(g, input, before), true);
    else if (g.querySelector('.implied')) choose(g, options(g).filter(function (i) { return i === input || i === before[before.length - 1]; }));
    else choose(g, options(g).filter(function (i) { return (before.indexOf(i) >= 0) !== (i === input); }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
    input.dispatchEvent(new Event('input', { bubbles: true }));
  });

  // arrows also move among the options that are checkboxes
  document.addEventListener('keydown', function (event) {
    var g = event.target.matches('.facets fieldset input[type=checkbox]') && event.target.closest('fieldset');
    var move = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
    if (!g || !move) return;
    event.preventDefault();
    var row = inputs(g);
    row[(row.indexOf(event.target) + move + row.length) % row.length].focus();
  });

  // capture: before the page reads the choice
  document.addEventListener('input', function (event) {
    var input = event.target;
    var g = event.isTrusted && input.closest('.facets fieldset');
    if (!g) return;
    if (input === all(g) || !g.matches('[data-ordered]')) choose(g, [input]);
    else choose(g, upTo(g, input, input.type === 'radio' ? [] : options(g).filter(function (i) { return i.checked !== (i === input); })), true);
  }, true);
})();
