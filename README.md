# Ešus

Songs with chords as plain text files, and the scripts that turn them into the website
[Ešus](https://vaclavblazej.github.io/esus/).

**Found a mistake?** Press Feedback on the website or open an
[issue](https://github.com/vaclavblazej/esus/issues/new).

| Path | Contents |
|---|---|
| `songs/czech/`, `songs/english/` | Songs well known in Czechia; Slovak ones are in `czech` |
| `extras/czech/`, `extras/english/` | Songs I like that few others would look for |
| `extras/melodies/` | Melodies and solos without the rest of the song |
| `docs/` | The format of the songs, its header schema, a comparison with other websites |
| `docs/dev/site.md` | How the website works |
| `scripts/` | The website and the tools |

## Use the format and the parser

Songs are `.tab` files: a YAML header, then chords above lyrics. [Write a song](docs/new_song.md)
goes through the format step by step. The exact rules are in the
[tab format](docs/tab_format.md), every header field in the
[header reference](https://vaclavblazej.github.io/esus/docs/tab-header.html)
([JSON Schema](docs/tab-header.schema.json)).

The parser is one file, [`scripts/code/tab_parser.py`](scripts/code/tab_parser.py). Copy it anywhere;
it needs Python 3.10 or newer and PyYAML. It prints a song as JSON and warns about common mistakes:

```
python3 tab_parser.py "Artist - Song.tab"
```

From Python, `tab_parser.parse(text)` returns the same data. The top of the file describes the output.
To check headers against the schema, run `scripts/check_headers.py PATH...`.

## Add or fix a song

1. [Fork](https://github.com/vaclavblazej/esus/fork) the repository.
2. Write the song step by step with the [guide](docs/new_song.md) ([česky](docs/new_song.cs.md)) and put it in its folder.
3. Say in `source` where the tab came from.
4. Open a pull request.

## Work on the website

Run `./run` with [`uv`](https://docs.astral.sh/uv/) installed. It opens the site in your browser and
updates it whenever you save a file. [How the website works](docs/dev/site.md) describes each script.

## License

The code in `scripts/` and the tab format (`docs/tab_format.md`, `docs/tab-header.schema.json`) are under the [MIT license](scripts/LICENSE). It does not cover the songs.

By sending a change you agree to the same: code and format under MIT, transcriptions and notes under CC0 1.0.

The lyrics and music of each song belong to the people who wrote them: its lyricists and composers. Whatever rights I have in the transcriptions, arrangements and notes, I give up under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/): use them freely, without asking or naming me. The sources used to create them are listed under `source` at the top of each song's file, where known.
