# AGENTS.md

A personal collection of guitar songs (chords + lyrics) and melodies stored as
plain-text `.tab` files, plus a few scripts that render them to a static
website named Ešus (https://vaclavblazej.github.io/esus/, deployed by CI). The repo is
mostly data, not code.

Some songs are symlinks to another file (e.g. a cover pointing to the
original); edit the target, not the link.

**`STATUS.md`** holds the current state and the plan for what to do next. Read
it first; update it when the state or plan changes. Keep it very short and
don't name songs in it; what one song needs goes in its `status`.

Both files describe only what is true now — no history, no "used to be",
nothing that is no longer the case. Remove statements that stop being true.

## Layout

| Path | Contents |
|---|---|
| `songs/czech/` | Complete Czech/Slovak songs |
| `songs/english/` | Complete English songs |
| `extras/czech/` | Czech/Slovak songs the owner likes that few others would look for |
| `extras/english/` | English songs the owner likes that few others would look for |
| `extras/melodies/` | Melody/solo-only arrangements (no full song), for practicing; any song fits |
| `docs/tab_format.md` | Full `.tab` format specification — read this before editing tabs |
| `docs/other_sites.yaml` | Other websites with songs compared with this one: facets (yes, no, unknown) with the date they were checked; `scripts/other_sites.py` renders it under Docs and stops the build on a missing date |
| `README.md` | Contributor-facing intro, ASCII-tab symbols, guitar theory notes |
| `scripts/` | Site generator, header tools (see below) |
| `.claude/skills/review-song/` | Skill for reviewing a song with the owner: researches suggestions for what is left, applies the confirmed ones |
| `.github/workflows/pages.yml` | CI: checks headers and links, builds and deploys the site, fails on new warnings |

`songs/` holds only songs well known in Czechia (Czech/Slovak songs, and
English songs popular among Czechs); songs the owner likes but the general public
wouldn't look for go to `extras/`.

An extras song in another language gets an `extras/<language>/` directory.
If a new category directory is added, also register it in `scripts/build_site.py` (`CATEGORIES`);
a new language directory also goes in `LANGUAGES` there.

## `.tab` files

- Filename is `Artist - Song Title.tab` (or just `Song Title.tab` for folk
  songs, which have `artist: traditional`). Filenames contain UTF-8
  diacritics — keep them, and quote paths in shell commands. Never rename
  files as a side effect.
- Header: YAML front matter between `---` lines, defined by
  `docs/tab-header.schema.json` (field reference: `scripts/schema_docs.py`).
  `title`/`artist` must equal the filename. Required: `title`, `artist`,
  `capo`, `pitch`, `tuning`, `time` (time signature, `4/4`), `tempo`
  (beats per minute), `source`. Optional `key`: the key the
  chords are written in (`G`, `Em`). Never guess a value; if a
  field is unknown, leave it out so the checker flags it. Only exceptions:
  the defaults `capo: 0`, `pitch: 0`, `tuning: standard`, and a `key`
  guessed from the chords, are allowed while `status.checked` does not list
  that field.
- `status` holds only what a human knows, all optional: `checked` (fields
  compared with the recording, `tab` = played through, each by name; add to it
  only what the owner confirmed), `missing` (parts not written down) and
  `notes` (what to do, doubts, problems with the transcription). The level
  (draft, written, checked, done), the rank (1–10) and what is left are worked
  out by `scripts/progress.py`; never write them into a file.
- Each `source` entry needs a `url` or a `note` (e.g.
  `note: by ear from the studio recording`); its other fields are optional.
- Body: each section label is `[Name]` at column 0 (any line starting with `[`
  starts a section) and its chord/lyric lines are indented with 4 spaces; ASCII
  tab lines start at column 0. An optional `[Tablature]` block with ASCII
  tablature goes at the very end.
- Chords sit on their own line aligned above the syllable they change on, or on
  the label line as a pattern for the whole section (`[Verse] Am G C F  [2x]`),
  never as an aligned chord line there. Every lyric line has chords: a chord
  line directly above it (a lone `-` where no chords play) or label-line
  chords.
- `[repeat Chorus]` = the section is played again exactly as the earlier
  `[Chorus]`; its text and chords are still written out in full below the label
  (word for word, checked by the build), so the player never jumps back.
  Exception: a section with ASCII tab is not copied; its `[repeat X]` is only
  the label.
- Use English chord names (`B` = B natural, `Bb` = B flat); convert `H` to
  `B` and `mi` to `m` (`Hmi` → `Bm`) when adding or touching a file, padding
  with spaces so later chords keep their columns. A plain `B` in a Czech file
  may mean B flat: convert it to `Bb` only when the key shows it; otherwise
  keep it and add a note to `status` to check it.
- How a section is sung or played goes after the label, not in the name:
  `[Verse 1]  (female, quiet)`; known words are listed in `docs/tab_format.md`
  (Styles).
- `?` = unknown chord, `X?` = uncertain chord, `[3x]` = repeat count (only this
  spelling, after the label or after a chord sequence:
  `[repeat Chorus]  [2x]`).
- `+` at column 0 (`+   extra line`) marks an extra line or extra chords
  compared to the other occurrences of a section, and is the only way to add
  lines to a `[repeat X]`. Details: `docs/tab_format.md`.
- Whitespace is meaningful: chord alignment depends on exact column positions,
  and 2–3 spaces in lyrics mark singing pauses. Never reflow, trim or
  re-indent song content, and don't convert spaces to tabs.

When adding a song, follow an existing file in the same directory as a model and
include a `source` entry pointing to where the tab came from.

## Scripts

**No generated files are committed.** The site, including the header
reference, is built by CI on every push to `main`. Python deps:
`pip install -r scripts/requirements.txt`.

- `build_site.py [OUT]` — builds the site into `_site/` (gitignored): one page
  per song via `code/convert.py` (tab on stdin → HTML fragment on stdout,
  `warning: LINE: msg` lines on stderr, exit 24 on a parse error) with the
  header block from `song_header.py` (playing fields, each a box with a small
  title over the value, with the transpose controls
  and the tempo button among them, capo and pitch highlighted, or hidden when 0;
  at the right end of the row the buttons How to play: chords, beats, the
  `[Tablature]` block (shown only here, not in the tab, nor in print), notes;
  and Info, with the symbol of the level (gray ring for draft, yellow half
  circle for written, full yellow one for checked, green check for done):
  level, rank, what is left, authors,
  source, media and "Edit on GitHub"/"Raw .tab" links, to the symlink target
  for covers),
  the home page with every song, each tagged with the folders of its path
  (`data-tags="extras czech"`) for the search facets and extras in a second
  list below a line, pages that redirect old list links (one per category,
  `extras/index.html`, `all.html`) to the home page with the facets of
  their folders (`?extras=1&lang=czech&state=all`; melodies only get `?extras=1&state=all`), a `404.html` with the home page's song list
  (its links resolve against `<base href>` = `SITE_URL`, so in a local
  preview it loads the live site), `tempo.html` (tap tempo
  and a metronome; in the top bar's nav), and `docs/` rendered from
  Markdown plus the schema reference. Marks each tab `<pre>` with its longest
  line (`--cols`) so CSS shrinks the font to fit narrow screens (tabs never
  wrap). Runs from any directory.
- `style.css`, `favicon.svg` — copied to the site root; every page links them.
  Every page starts with the same sticky top bar (`<header class="bar">`),
  whose content (`.bar-in`) is at most `60rem` wide, however wide the page
  is (on song pages everything but the tab lines up with it; only the tab
  uses the whole width): `♪ Ešus⁴` (the logo, `SITE_LOGO`; everywhere else the name is `Ešus`, and `esus` only where `š` cannot be used, like URLs), on the right the links Chords, Tempo and Docs (`.pages`) and
  a `.tools` box that the scripts fill with their buttons. Between them is
  the song search (`.site-search`), on every page: a field with a magnifying
  glass button, on song pages only the button until the search opens in
  place of the song name (`.searching`). Without scripts it leads to the
  home page (`?q=`). When the bar is
  too narrow for the links beside the song name on one line, `theme.js`
  moves them into the first section of the Settings menu. On song pages the `♪` leads back to the
  song list, the song name and the artist (which moves below it or is cut
  off first on narrow screens; it links to the list searched for the
  artist, `?q=`) stand in place of the logo.
  `style.css` ends with the print rules.
- `strings.json`, `i18n.py`, `i18n.js` — the site in English (US) or
  Czech. `strings.json` holds every UI text under a key, in both languages
  (plural forms as `Intl.PluralRules` names them; `i18n.py` checks it on
  every build). Pages are built in English and each text carries its key
  (`data-i18n`, `data-i18n-html`, `data-i18n-title`, … with
  `data-i18n-args`; use `i18n.tag()`, `i18n.markup()`, `i18n.attrs()`).
  `build_site.py` writes `i18n.js` with the strings filled in; it is loaded
  first, without `defer`, and translates the page while it is parsed. Its
  Language section of the Settings menu (Auto/English/Čeština; Auto is
  Czech for Czech or Slovak browsers) switches every text at once and fires
  `langchange`; scripts make their texts with `i18n.t()` or `i18n.bind()`.
  Song content (except standard section names and styles), notes, missing parts, build warnings and the docs text stay as
  written (the docs pages say so in Czech); tabs of Czech/English songs
  get `lang="cs"`/`lang="en"`. A new UI text goes into `strings.json` in
  both languages.
- `theme.js` — the Settings menu on every page: the gear in the top bar
  opens it over the shaded page, like the pages of `overlay.js` but only as
  tall as its content, so changes show in the song below. The gear, the
  shade, Escape, Back and the song name close it. `setOver()` keeps what is
  open (`"settings"` or a page address) in one history entry
  (`history.state.overlay`) and fires `overlaychange`; `coverPage()` makes the
  page below inert.
  `settingItem()`, `settingChoices()`, `settingGroup()` add sections to
  it, each titled left of its options; `settingIcon()` draws the icon that
  each option has. While Auto is chosen, the option it stands for now is
  underlined (`inUse()`). Has the theme section (Auto/Light/Dark); loaded
  without `defer` so the saved choice (`data-theme` on `<html>`) applies
  before the first paint.
- `notation.js` — Show and Chord names sections of the Settings menu, loaded without
  `defer` like `theme.js`. Chord names Auto/English/German: German shows
  `B` as `H` and `Bb` as `B` (minor stays `m`); Auto picks German when the
  site is in Czech or the browser's first language is German. `transpose.js`
  renders it; the files stay in English. `chordName()` draws every chord name
  with its extension raised (`Em⁷`, `G⁷/B`; `.ext`), in tabs without changing
  the columns. Show is Text (hides all
  chords; ASCII tab stays), Chords (no beams above them) or Beat bars
  (everything, the default): `data-display` on `<html>`.
- `offline.js`, `sw.js`, `manifest.webmanifest` — offline use: a "Download
  all" button in the Settings menu saves every file listed in
  `offline.json`
  (written by `build_site.py`, with their size and a version hash of the whole site) into
  the browser cache, straight from the network (the `X-Tabs-Save` header
  makes `sw.js` let those requests through). The service worker serves
  pages from the network and falls back to that cache (and to `404.html`
  for unsaved pages; a saved copy also answers after 4 s for a page or 1 s
  for other files on a slow connection), refreshing saved
  entries as they are visited. The button offers an update when the site's
  version changed; Delete drops the saved copy; beside them a line tells the space the saved copy takes or
  the download size, with a progress bar while saving (files and MB); a dot on the gear shows that, a running save or a
  failure.
- `overlay.js` — on every page but the home page and `404.html`: opens
  pages over the current one in an `<iframe name="overlay">` below the bar,
  with the page shaded behind it. The search in the top bar opens the song
  list (`index.html`) this way: on typing, by the magnifying glass and on
  song pages by the song name; what is typed is passed to the list in the
  frame, and Back from a found song shows the search again. On song pages
  the links Chords, Tempo and Docs open the same way, as does the "Tap tempo"
  link that `song_header.py` puts in the header block of a song without a
  `tempo`; the same link again closes the page.
  The song name (the cross beside an open search), the shade, Escape and Back close it, and opening
  the settings replaces it; a link in it to any other page replaces the
  song. In the frame `theme.js` sets `class="embedded"` on `<html>`, which
  hides the page's own bar, and the page follows the settings changed in
  the song's bar (`storage` events). Also points the `♪` at the list as it
  was left.
- `keys.js` — keyboard shortcuts on every page: a key clicks the button (or
  focuses the input) whose `aria-keyshortcuts` lists it. Keys: `+`/`=`, `-`,
  `0` transpose; `[`, `]` text size; `m` song tempo; `/` song search (on
  `chords.html` the page's own search).
- `transpose.js` — transpose controls on song pages, after the key in
  the header block (`.transpose` in `.play`): −1/+1 and a key menu, joined in one box
  (−5 to +6 from left to right, in one row or two on narrow screens; the
  button that opens it shows the key, and the one joined to its left shows
  the shift and resets it to 0; both keep their width in every key; named from the header's `key`, which
  `build_site.py` puts in `data-key` on `<main>`, or else from the first
  chord), each key's button colored green to red by how hard the
  song is in it (chord levels from `chord_difficulty.json`, which
  `build_site.py` writes into the script: 0.6 × average level, each chord
  weighted by the fourth root of its uses, + 0.4 × the hardest chord; a
  chord missing from the table counts as its plain triad). Rewrites the
  `<span class="chord">` that `convert.py` puts around the chords of chord
  lines and label patterns (not above ASCII tab or in `[Tablature]`).
- Sections: `convert.py` makes each a `.tab-section` with a bar at the left
  (`.chorus`: orange bar and tint, `.verse`: blue-green bar, others gray;
  `KINDS`), its name as a small
  heading (`<b>`; `.again` with a sign for `[repeat X]`), `[2x]` as `2×`
  (`.times`) and extra lines with a `+` in the margin (`.plus`). A standard
  section name (`section.*` in `strings.json`), alone or with a number, is
  translated; `data-written` keeps the name from the file. Known styles in
  parentheses after the label (`style.*` in `strings.json`), like
  `[Verse 1]  (female, quiet)`, are shown in small italics (`.style`), translated in the same way. The rest of the page text
  stays that of the file, which `suggest.js` counts lines in and copies:
  the brackets and "repeat" (`.br`) and the indent common to the section
  (`.ind`, at most 4 spaces, not beside ASCII tab) are only hidden by CSS and
  left out of `--cols`. `--after` is the number of empty lines after a section.
- ASCII tab lines are drawn like a typeset staff: `convert.py` wraps their
  dashes (`.st`) and bars (`.bl`, with `top`/`bottom` on the outer strings)
  in spans, and `style.css` hides those characters and draws lines instead;
  the text stays the same for copying.
- Chord lines: `convert.py` wraps each with its line break in `.chord-line`
  (hidden when only the text is shown) and in `<span class="above">` (CSS
  puts the space above it; with `lyric`, when a lyric line follows, it also
  moves down toward it), rests (`-`) in
  `.rest` and duration suffixes in `.dur` (shown small and gray). Chords and
  rests with a suffix get beams above (`data-beams`, like note beams) that
  also cover the suffix: it sits in a `.gap` span, which also joins
  neighbours within one bar (the first number of `time`; 4 if unset).
  A plain chord lasts a whole bar; `.` = 2 beats, `;` = 3, `'` = 1,
  `"` = ½, and the marks of one chord add up (`E'"` = 1½).
  A tuplet `{Em. Bm'}'` (braces and the suffix after them in `.tuplet`)
  scales the lengths inside to fill the outer one; its chords carry the
  result in `data-length`, in half beats (`4/3`).
- `beats.js` — hint bubble on song pages for chords and rests (hover with a
  mouse, tap on touch): the chord, what its duration mark means and its
  diagram (`chordHint()` in `chords.js`). It opens above the chord, else
  below it, else beside it.
- `panels.js` — the buttons How to play and Info on song pages: each opens its
  panel below the row, one at a time. The open one is kept in the address
  (`#how`, `#info`).
- `bars.js` — under How to play on songs with a `time`: each section as bars
  with counted beats, every chord as wide as it lasts. Equal sections share
  one table, styled like the sections of the tab (gray when a verse and a
  chorus share it), `[repeat X]` is left out and repeated rows get a count (`3×`).
- `suggest.js` — the feedback panel on every page, opened by the Feedback
  button in the top bar (an icon on narrow screens) or by the button shown beside selected text,
  which adds the selection to the panel as a part. It takes the right third
  of the window and the page below the top bar gets narrower (`has-suggest`
  on `<html>`); under `56rem` it covers the whole screen, Back closes it and
  "Select text on the page" hides it to pick a part. Closing keeps the
  draft; Discard clears it. Each part has the selection (read-only,
  numbered), an edit box below it in the same columns, and the changes as a
  diff; the panel opens a prefilled GitHub issue or email (to the owner)
  with those unified diffs (the selected text when nothing changed) and the
  comment. In a tab a part is the whole selected lines of the `.tab` file,
  with line numbers (`data-line` on each `.tab-section` from `convert.py`,
  the file path in `data-source` on `<main>`), as written before
  `transpose.js` changes the chords, so it must load before that script. A
  page open over a song has its own panel, which the song's button opens.
- `textsize.js` — Text size section (A−/A+ and an Auto switch) of the Settings menu on
  song pages; scales only the tab's font size, kept in the browser. With Auto
  (the default) the chosen size is the smallest one and `fit.js` may enlarge
  it; off (`data-autosize="off"` on `<html>`) it is used exactly.
- `fit.js` — Columns section (Auto, 1–4) of the Settings menu on song pages,
  and the layout of the tab. Auto picks the fewest columns with which the tab
  overflows the window (below the song's header, unscrolled) the least; a
  chosen number is reduced when the columns would be empty or not fit side by
  side. If the tab then fits, the font grows by up to 4 px (`GROW`) while it
  still fits, unless Auto in the Text size section is off. The columns are
  centered (`.fitted` in `style.css`). Runs again when the window, the text
  size, the key or the shown parts change. In print and without scripts,
  `style.css` alone sets the layout.
- `metronome.js` — metronome clicks timed by the Web Audio clock
  (`window.Metronome`: bpm, time signature, subdivision; accents bar 1 and,
  in `6/8`-like times, each group). On song pages with an integer `tempo`
  (`data-tempo`, `data-time` on `<main>`) it turns the tempo
  in the header block into a button that plays two bars of that tempo, flashing on each beat, then stops.
- `tempo.js` — `tempo.html`: tap any key or the pad. The bpm is the slope of
  the least squares line through the taps, with its likely error, both to a
  tenth (`96.3 ± 0.4`), and a note when it is steady. Outliers (hollow in the
  plot: taps too soon after another or far from the median line) are left
  out, a gap of two beats counts as a missed tap (a small gray dot), and four even gaps in another tempo start a new
  measurement. After a pause over 2.5 s the result stays until the next tap,
  which starts over. A plot behind the number on the pad shows how late or early each
  tap was against the line. Buttons halve or double the tempo. The metronome has a typed bpm,
  time signature and subdivision, with a circle for each beat and smaller
  ones for the subdivision; `?bpm=120&time=3/4` presets the metronome.
- `search.js` — the song list, filtered by the search in the top bar; by title and artist,
  ignoring case and diacritics, and by the facets: an Extras toggle (off:
  extras are hidden), a language choice
  (All/Czech/English; a language hides songs without one, like melodies) and
  a state choice (all or one level of `progress.py`, from `data-state`; shown as the
  symbols of the Info button, named in their tooltips), at first only done songs. When fewer than 10 songs
  match, more are listed below them after a line: first the other states
  (unless a state other than done is chosen), then, if still fewer than 10,
  extras. The songs are sorted by name, the artist after it (a long name is cut
  off so the artist stays visible). Before the name
  stand the state symbol, unless all songs of that list (above or below the
  line) are in the chosen state, and the language code (`CS`) unless
  one language is chosen (`♪` for melodies, which have none),
  bars for how hard its chords are, unless a difficulty is chosen, and `+`
  for extras, as on the Extras toggle.
  The difficulty choice (all or levels 1–5; a level also chooses the lower ones,
  tapped again only itself; `?level=1,2`) also hides songs
  without chords. Each choice has a bar with its name that chooses all, which
  tints every option joined below it (`facet()` in `build_site.py`).
  The search and the facets are kept in the address
  (`?q=nohavica&extras=1&lang=czech&state=written`; `state=all` for all, none
  for done) and, for the `♪` of song pages, in
  `sessionStorage`; the facets also in `localStorage` for 2 hours since the
  last use (`facets.js`), used when the address has none of these and no
  search. Focused on load where there is a mouse
  (not on touch screens, where the keyboard would cover the list).
- `progress.py [--next | PATH...]` — how far each song is: level, rank and
  what is left, from its header and the output of `convert.py` (rules in
  `docs/tab_format.md`, Status). The site uses it; run alone it prints counts
  of all songs, `--next` the first song that is not done.
- `difficulty.py` — sorts a song into levels 1 (very easy) to 5 (very hard)
  for the song list, by the score of its chords as written; the formula is
  the one in `transpose.js`, so change both.
- `chord_difficulty.json` — hand-made rating 1–5 of how hard each chord
  of the songs and of `chord_shapes.json` is to play (no capo, usual hold),
  and of the easier holds of some barre chords, used on `chords.html` (the
  score of a song counts the usual hold). Rate a new chord when a song or a
  shape adds one; an easier hold without a rating stops the build.
- `chord_order.json` — hand-made order 1–5 in which people usually learn the
  chords, whatever their difficulty (`F` is 2): by chord, else by chord type,
  else 5. A name missing from `chord_shapes.json` stops the build.
- `chords.js`, `chord_shapes.json` — `chords.html` (in the top bar's nav): a
  diagram of each common chord type on all 12 roots plus the slash chords of
  the songs, with finger numbers in the dots, under a heading for each step
  of the learning order. Four choices, built like the
  facets of the song list (`facet()`): the learning order (1–5 from
  `chord_order.json`, at first 1 and 2), the difficulty
  (1–5 from `chord_difficulty.json`, at first all; shown as the
  difficulty bars of the song list, also beside each chord when levels are
  mixed), the root and the kind (major, minor, 7, sus…), which `chords.js`
  works out from the name (`G/B` counts as `G`). A search, a root or a kind also
  finds chords outside the chosen order and difficulty, listed below a label. The
  choices are kept in the address (`?order=1,2,3&root=A&kind=seventh`) and,
  like those of the song list, for 2 hours in `localStorage`. `chordDiagram()` draws one as an SVG from its shape
  (`x32010 x32010`: frets, then fingers, from low E; easier holds follow the
  usual one). `build_site.py` writes the shapes into the script. Each chord
  is there once: `C#` also stands for `Db`, `sus4` for `4`, `add9` for
  `add2`, `dim` for `-dim`. On song pages it draws the song's chords under
  How to play, in the current key (`transpose.js` sends them in a
  `songchords` event); a chord without a shape shows a simpler one (`Bb/A` →
  `Bb`). Add a shape when a song adds a chord that is
  missing. `others` in the JSON lists more holds of a chord, each with its
  difficulty; every hold without open strings is also moved to the other roots
  of its type. A `+3 more` button on `chords.html` opens them; song pages show
  only the usual and easier holds. A hold that repeats an open chord higher on
  the neck is labeled `E shape, fret 1`, and the "By shape" toggle shows each
  such shape once, with buttons that move it.
- `chord_families.py` — works out those moved holds and shapes on every build.
- `measure_layout.py` — counts tabs that fit at phone, tablet, laptop and
  desktop sizes in headless Chrome.
- `preview.sh [PORT]` (`./run` in the repo root links to it), `preview.py` —
  serves the site at http://localhost:8000/ and opens it; watches the files,
  rebuilds after a change (only changed songs are converted again) and
  reloads the open pages. Prints new warnings; a failed build keeps the last
  good site. Use it to check how the site looks before pushing.
- `check_links.py [SITE]` — fails (exit 1) on internal links, assets or
  `#fragments` in the built site that don't exist; CI runs it after the
  build.
- `new_warnings.py OLD_LOG NEW_LOG` — compares `check_headers.py` +
  `build_site.py` output, matching warnings by file name and message (not directory or line);
  exits 1 on new ones. CI's `warnings` job runs it against the commit
  before the push, or the main a PR merges into.
- `check_headers.py PATH...` — validates headers against the schema; prints
  warnings with a fix for each, always exits 0 (`--summary` for counts only).
- `schema_docs.py [OUT]` — prints the header reference generated from the
  schema; edit the schema, never the generated text.
- `migrate_header.py PATH...` — converts a song written with the old
  `key: value` header (lines, then two blank lines) to YAML, adding the
  defaults, unchecked; skips symlinks and files
  that already have YAML. All tabs in the repo already use YAML.

There are no tests. `convert.py` is a minimal, strict parser of the YAML header
(needs PyYAML) and the body; a tab it can't parse is rendered as a raw `<pre>`
page. The build log lists parse failures and format warnings with file and
line, then a summary count. A parse failure or warning is not necessarily a bug
in the tab, but don't introduce new ones. To check a file (warnings and errors
on stderr):
`python3 scripts/code/convert.py < "songs/english/Some - Song.tab" > /dev/null; echo $?`

## Conventions

- Commits are small and use Conventional Commits: `type: desc`, imperative
  lowercase (`feat: add <song>`, `fix: <song> chords`, `docs: ...`,
  `chore: ...`).
- Work directly on `main`; use a branch only for risky experiments. Push only
  to test a big change on the live site.
