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
- All tabs parse and use YAML headers. `python3 scripts/progress.py` counts
  the songs by level and rank, and what is left in them.
- Most `capo`/`pitch`/`tuning` values are unchecked defaults, and most keys are
  guessed from the chords.
- A few Czech folk-like tabs have no `artist` (owner to decide: real artist or
  `traditional`).
- One song needs a notation for "once on the repeat".

## Next

- Owner reviews songs one by one with the `review-song` skill, driven by
  what `progress.py` lists for each song, filling in `time` and `tempo`.
- Site work: pick from To decide.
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
- Chord diagrams: owner to check the fingerings, the difficulty ratings and
  the learning order.
- Chord sound: play a chord on click.
- Play along with a video: the tab scrolls in time with the recording (needs
  timing data per song).
- Guitar tuner that uses the microphone.
- Print options: columns, margin, font size, with or without chords.
