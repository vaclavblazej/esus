# Write a song

From an empty file to a finished song, one step at a time. You need a recording, a
guitar and a text editor with letters of equal width (Notepad, Kate, VS Code). Each
step links to the exact rules in the [tab format](tab_format.md).

You don't have to finish everything. A song with gaps is welcome if the gaps are marked.

## 1. Create the file

Name it after the artist and the song. A folk song has only its name.
In Notepad, choose “All files” when saving, or it adds `.txt`.

```
Example Band - Paper Boats.tab
```

[Rules: file naming](tab_format.md#file-naming)

## 2. Fill in the header

The file starts with facts about the song, between two `---` lines:

```yaml
---
title: Paper Boats
artist: Example Band
capo: 2
pitch: 0
tuning: standard
key: G
time: 4/4
tempo: 96
source:
  - note: by ear from the studio recording
---
```

| Field | How to find it |
|---|---|
| `title`, `artist` | the same as in the file name; `traditional` for a folk song |
| `capo` | the fret of the capo, `0` without one |
| `pitch` | `0`; `-1` if you must tune all strings a semitone down to match the recording |
| `tuning` | `standard`, or for example `drop D` |
| `key` | mostly the chord where the song comes to rest, as you play it: `G`, `Em` |
| `time` | count along: `4/4`, `3/4` for a waltz, `6/8` |
| `tempo` | beats per minute; tap it on the [Tempo](https://vaclavblazej.github.io/esus/tempo.html) page |
| `source` | a link (`- url: https://...`) or a note about where the chords come from |

**Don't guess.** Leave out what you don't know.

[Rules: header](tab_format.md#header-block) · [all fields](tab-header.md)

## 3. Write the words

Split the song into sections. The name of a section goes in square brackets at the
start of a line, always in English: `[Intro]`, `[Verse 1]`, `[Chorus]`, `[Bridge]`,
`[Solo]`, `[Outro]`. Indent the words below it by 4 spaces. Use spaces, not tabs.

```
[Verse 1]
    Paper boats are sailing down the street
    Rain has washed the summer from my feet

[Chorus]
    Oh, let the river run
    Carry me into the sun
```

Two or three spaces inside a line mark a pause in singing.
Lines of up to 50 characters fit on a phone.

[Rules: sections](tab_format.md#sections) · [lyrics](tab_format.md#lyrics-conventions) · [line length](tab_format.md#line-length)

## 4. Put chords above the words

Each line of words gets a line of chords above it. A chord starts above the syllable
where it changes:

```
[Verse 1]
    G               D
    Paper boats are sailing down the street
    Em              C          D
    Rain has washed the summer from my feet
```

Use English names: `B` and `Bb` for the Czech and German `H` and `B`, `Am` for `Ami`.
The website can show them as `H` and `B` again.

[Rules: chord placement](tab_format.md#chord-placement) · [chord names](tab_format.md#chord-notation)

## 5. Mark how long chords last

A chord lasts a whole bar. If it lasts two bars, write it twice: `D D`. If it is shorter, add a mark right after it: `C'` is 1 beat,
`C.` 2 beats, `C;` 3 beats, `C"` half a beat. Here `C` and `D` share one bar:

```
[Verse 1]
    G               D
    Paper boats are sailing down the street
    Em              C.         D.
    Rain has washed the summer from my feet
```

The marks add up, so `E'"` lasts a beat and a half.

[Rules: duration](tab_format.md#duration-suffixes) · [triplets](tab_format.md#tuplets)

## 6. Parts without words, and repeats

Chords without words go after the name of the section. `[2x]` means play it twice:

```
[Intro]  G D Em C  [2x]
```

When a section comes back, start its name with `repeat` and write it out again, so the
player never has to jump back. A `+` at the start of a line marks what is extra this time:

```
[repeat Chorus]
    C           G
    Oh, let the river run
    C.       D. G
    Carry me into the sun
+   C.       D. G
+   Carry me into the sun
```

A passage sung twice in a row goes between `[:` and `:]`:

```
    C.       D. G
    [: Carry me into the sun :]
```

Say how a section is played in parentheses after its name, also in English: `[Verse 2]  (quiet)`.

[Rules: repeats](tab_format.md#repeat-markers) · [the `+`](tab_format.md#the-prefix) · [styles](tab_format.md#styles)

## 7. Mark silence and doubts

A lone `-` means no chords play. `C?` is a chord you are not sure of, `?` one you don't
know. The length comes before the question mark, `C.?`:

```
    -
    Paper boats are sailing down the street
    Em              C.?        ?.
    Rain has washed the summer from my feet
```

[Rules: unknown chords](tab_format.md#unknown-or-uncertain-chords)

## 8. Add a solo

Write solos and picking as tablature. These lines start at the very left, the thinnest
string on top, and a number is a fret:

```
[Solo]
   G           D
e|-3---2-0---|-2-------0-|
B|-------3---|-3---3-----|
G|-----------|-----2-----|
D|-----------|-----------|
A|-----------|-----------|
E|-----------|-----------|
```

Picking for the whole song can go at the very end, in a section named `[Tablature]`.

[Rules: tab lines](tab_format.md#tab-lines-and-melodies) · [tablature](tab_format.md#the-tablature-section) · [symbols](tab_format.md#ascii-tab-technique-symbols)

## 9. Say what is left

If something is missing or unsure, add `status` to the header, above `source`. Put notes in quotes. List in `checked` only
what you compared with the recording, and `tab` once you have played it all through:

```yaml
status:
  checked: [capo, tuning, time, tempo]
  missing:
    - solo
  notes:
    - "the last chord of the chorus may be wrong"
```

[Rules: status](tab_format.md#status)

## 10. Send it

Press Feedback, choose email and attach the file. We will check it.

If you know Git and Python, check it yourself in the
[repository](https://github.com/vaclavblazej/esus) and open a pull request:

```
python3 scripts/code/tab_parser.py "Example Band - Paper Boats.tab" > /dev/null
python3 scripts/check_headers.py "Example Band - Paper Boats.tab"
```

## The whole song

```
---
title: Paper Boats
artist: Example Band
capo: 2
pitch: 0
tuning: standard
key: G
time: 4/4
tempo: 96
status:
  checked: [capo, pitch, tuning, key, time, tempo]
source:
  - note: by ear from the studio recording
---

[Intro]  G D Em C  [2x]

[Verse 1]
    G               D
    Paper boats are sailing down the street
    Em              C.         D.
    Rain has washed the summer from my feet

[Chorus]
    C           G
    Oh, let the river run
    C.       D. G
    Carry me into the sun

[Verse 2]  (quiet)
    G                D
    Streetlights are waking one by one
    Em                C.        D.
    Nobody told them  the day is done

[repeat Chorus]
    C           G
    Oh, let the river run
    C.       D. G
    Carry me into the sun
+   C.       D. G
+   Carry me into the sun

[Outro]  G D Em C  G
```
