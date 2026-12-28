# Status

## Now

- The site, Ešus (https://vaclavblazej.github.io/esus/) is built and deployed by
  CI: song pages with transpose, English/German chord names,
  print and offline use, tabs fitted to the screen (automatic or chosen
  columns and text size), a song search in the top bar of every page, a song list with facets (extras,
  language, state, difficulty), settings opening over the page, the UI in English or Czech (switched live),
  a feedback panel (suggested changes as diffs in a prefilled GitHub
  issue or email), a
  tap tempo page with a metronome (song pages play their `tempo`), and the
  other pages opening over the open song.
  Details of each feature are in `AGENTS.md`.
- 191 tabs, all parse and use YAML headers; 15 are `complete`, 168
  `review`, 8 `incomplete`, so capo/pitch/tuning are mostly defaults.
- Every tab with chords has a `key`. Guessed keys have a todo to check them.
- Missing header data: `time` in 172 tabs, `tempo` in 173, `source` in 31,
  `artist` in 4 Czech folk-like tabs (owner to decide: real artist or
  `traditional`).
- Format warnings: 198 sections in 69 songs have lyrics without chords;
  one song needs a notation for "once on the repeat".
  42 tabs have a todo to check copied chords.

## Next

- Owner reviews songs one by one with the `review-song` skill, driven by
  each song's `todo`, filling in `time` and `tempo`.
- Site work: pick from To decide.
- Infer how complete a song is from its properties (missing header fields,
  unknown chords, lyrics without chords, open `todo`), not just from
  `status.state`.
- Add a media field for who uploaded a recording (an official recording
  uploaded by a fan), e.g. `upload: official | unofficial`.

## Later

- Maybe the songbook again; restore it with
  `git checkout b04c20d -- scripts/latex.py scripts/latex.sh scripts/latex`.

## To decide

- Status badges on song lists (owner: talk later).
- Auto-scroll on song pages.
- Search the lyrics too (needs a small index built with the site).
- Browse by artist on the home page.
- Chord diagrams: owner to check the fingerings and the difficulty ratings.
- Chord sound: play a chord on click.
- Play along with a video: the tab scrolls in time with the recording (needs
  timing data per song).
- Guitar tuner that uses the microphone.
- Print options: columns, margin, font size, with or without chords.
