# AGENTS.md

Songs with chords in plain-text `.tab` files, and scripts that render them to the
website Ešus. Mostly data, not code. `README.md` has the folders and the basics.

## Read first

| Before you | Read |
|---|---|
| plan or pick work | `STATUS.md` |
| add a song | `docs/new_song.md`, then `docs/tab_format.md` |
| edit a song | the parts of `docs/tab_format.md` you need |
| change the website or a script | `docs/dev/site.md` (find the file's entry) |
| review a song with the owner | the `review-song` skill |

## Songs

- Whitespace is meaningful: chords align by column. Never reflow, trim or
  re-indent, and don't convert spaces to tabs.
- Never guess a header value; leave the field out. Add to `status.checked` only
  what the owner confirmed.
- Never rename files as a side effect. Names contain diacritics; quote paths.
- Some songs are symlinks; edit the target.
- Don't add new warnings. Check a file (output on stderr):
  `python3 scripts/code/tab_parser.py "songs/english/Some - Song.tab" > /dev/null`
  and `python3 scripts/check_headers.py "songs/english/Some - Song.tab"`

## Repository

- Commits are small and use Conventional Commits (`feat: add <song>`,
  `fix: <song> chords`).
- Work directly on `main`; use a branch only for risky experiments. Push only to
  test a big change on the live site.
- Never commit generated files.
- Each fact has one home. Put it where people look for it (`README.md`, `docs/`)
  and link to it from here. Docs describe only what is true now, no history.
- Update `STATUS.md` when the state or plan changes. Keep it very short, without
  song names; what one song needs goes in its `status`.
