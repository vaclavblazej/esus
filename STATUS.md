# Status

## Now

- The site (https://vaclavblazej.github.io/esus/) is built and deployed by CI;
  `docs/dev/site.md` describes each part.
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
- Songs: split lines over 70 characters, add the missing chords and fix the
  indents that the build warns about.

## Later

- Maybe the songbook again; restore it with
  `git checkout b04c20d -- scripts/latex.py scripts/latex.sh scripts/latex`.
- Better print; until then `style.css` keeps it only basic.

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
- What a capo makes the key sound like, shown beside it.
- Beams: one line means 2 beats, unlike in sheet music.
- Larger automatic text when there is room.
- The owner's email address written out in the feedback panel.
- Warn when a repeat leaves out the `+` lines of the original, and about nested tuplets.
- A hold for `C#7#9`.
- Column names that stay in view in the table of other websites on narrow screens.
- A shorter `docs/dev/site.md`.
