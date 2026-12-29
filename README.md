# Ešus

Songs with chords as plain text files, a parser for their format, and the scripts that turn
them into a static website. The format stores how long each chord lasts, so programs can read
the songs as well as people.

**Here to play?** Go to the [website](https://vaclavblazej.github.io/esus/). If you find a
mistake, press Feedback there or open an [issue](https://github.com/vaclavblazej/esus/issues/new).

## Use the format and the parser

A song is a `.tab` file: a YAML header, then chords above lyrics. A chord lasts a whole bar
unless a mark makes it shorter; `C.` is two beats (the header here is shortened):

```
---
title: Paper Boats
artist: Example Band
time: 4/4
---

[Verse 1]
    Em              C.         D.
    Rain has washed the summer from my feet
```

The parser is one file, [`scripts/code/tab_parser.py`](scripts/code/tab_parser.py). Copy it anywhere;
it needs Python 3.10 or newer and PyYAML. It prints a song as JSON and warns about common mistakes:

```
python3 tab_parser.py "Example Band - Paper Boats.tab"
```

In the output, each chord has its position and length:

```json
{"name": "C", "column": 20, "beats": 2, "uncertain": false}
```

From Python, `tab_parser.parse(text)` returns the same data. The top of the file describes all of it.

- [Tab format](docs/tab_format.md): the exact rules
- [Header reference](https://vaclavblazej.github.io/esus/docs/tab-header.html): every header field,
  also as a [JSON Schema](docs/tab-header.schema.json)

## Work on the website

Install [`uv`](https://docs.astral.sh/uv/) and run `./run`. It opens the site in your browser and
updates it whenever you save a file. [How the website works](docs/dev/site.md) describes each script.

## Repository layout

| Path | Contents |
|---|---|
| `songs/czech/`, `songs/english/` | Songs well known in Czechia; Slovak ones are in `czech` |
| `extras/czech/`, `extras/english/` | Songs I like that few others would look for |
| `extras/melodies/` | Melodies and solos without the rest of the song |
| `scripts/` | The parser, the website and the tools |
| `docs/` | The format, the guide to writing a song, how the website works |
| `STATUS.md` | The state of the project and what is planned |

## Add or fix a song

1. [Fork](https://github.com/vaclavblazej/esus/fork) the repository.
2. Edit the song, or write a new one with the [guide](docs/new_song.md) ([česky](docs/new_song.cs.md))
   and put it in its folder.
3. Say in `source` where the tab came from.
4. [Check the file](docs/new_song.md#10-send-it) and open a pull request.

Changes to the code go through a pull request too. A check fails if a pull request adds warnings.

## License

The code in `scripts/` and the tab format (`docs/tab_format.md`, `docs/tab-header.schema.json`) are under the [MIT license](scripts/LICENSE). It does not cover the songs.

By sending a change you agree to the same: code and format under MIT, transcriptions and notes under CC0 1.0.

The lyrics and music of each song belong to the people who wrote them: its lyricists and composers. Whatever rights I have in the transcriptions, arrangements and notes, I give up under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): use them freely, without asking or naming me. The sources used to create them are listed under `source` at the top of each song's file, where known.
