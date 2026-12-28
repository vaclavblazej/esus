#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Václav Blažej
"""Parser of the .tab song format: https://vaclavblazej.github.io/esus/docs/tab_format.html

Usage: tab_parser.py [FILE]   (default: standard input)

Prints the song as JSON; warnings and errors go to stderr as "warning: LINE: text".
Exits 1 if the file cannot be parsed. This file works on its own; it needs only
Python 3.10 or newer and PyYAML. From Python: parse(text) returns the same data as a dict.

    header    the YAML header
    sections  in the order of the file, each with
        line, name      line in the file; the label without brackets and "repeat"
        repeat          true for [repeat X]
        label           what follows the label, as written
        chords          the chord pattern of the label line
        times           N of [Nx] on the label line, else 1; null if several parts of
                        the pattern have their own counts (see label)
        lines           type (chords, lyrics, tab, text, blank), line, text as written,
                        extra (true if marked with "+"), and chords on chord lines
    warnings  line and message
    error     line and message, or null

A chord has its name (null for "?", "-" for a rest), column (from 0), beats
(null for a whole bar when the header has no time) and uncertain (written as "X?", or a name the format does not know).
Counts such as [2x] on chord lines stay in text. From [Tablature] on, no line is
read as chords or lyrics.
"""

import json
import re
import sys
from fractions import Fraction

class ParseError(Exception):
    def __init__(self, line_no, msg):
        super().__init__(line_no, msg)
        self.line_no, self.msg = line_no, msg

REPEAT = 'repeat '
REPEAT_ANY_CASE = re.compile(r'repeat\s', re.IGNORECASE)
COUNT_IN_LABEL = re.compile(r'(?<!\w)(\d+\s*[xX×]|[xX×]\s*\d+)(?!\w)')
COUNT_IN_PARENS = re.compile(r'\(\s*(\d+\s*[xX×]|[xX×]\s*\d+)\s*\)')
# a chord name: root, quality, optional bass ("C#m7", "Am(maj7)", "D6/9", "F#/C#")
CHORD_NAME = r"[A-G][#b]?(?:maj|min|dim|aug|sus|add|-dim|[mM]|[#b]?\d+)*(?:\((?:maj|add|sus|[#b]|\d)+\))?(?:/(?:[A-G][#b]?|\d+))?"
CHORD_ITEM = re.compile(rf"(?P<chord>{CHORD_NAME})(?![\w#])|[.;'\"*?+]|(?<!\S)\|+(?!\S)|(?<![^\s.;'\"])-+[.;'\"]*(?!\S)|\s+")
SKIPPED_CHORD = re.compile(rf"\[({CHORD_NAME}) skipped\]")
INDENT = 4
GROUPS = {'(': ')', '[': ']', '{': '}'}
TAB_LINE = re.compile(r'\|-|-\||^\s*\S?\s?\|\S')
TABLATURE = '[Tablature]'
GROUP = re.compile(r'\([^)]*\)|\[[^\]]*\]|\{[^}]*\}')
# a word that starts like a chord, e.g. "Fm#", "Cad2", "g"; not "verse:", "day" or picking "g14,12"
NEAR_CHORD = re.compile(r"(?!.*[a-z]{3})(?![a-z]{2,}$)(?![a-g]\d)[A-Ha-g][\w#/'.;\"+*-]*")
# German and Czech names: H, Hm, Ami
GERMAN_CHORD = re.compile(r"(?:H(?![a-z]{2})|[A-H][#b]?mi(?!n))[\w#/'.;\"+*]*")
LATE_SUFFIX = re.compile(r"(?<!\S)[A-G][^\s?]*\?[.;'\"]")

def chord_spans(text):
    """Spans of the chord names if text is only chords and fillers, else None.

    Fillers: duration suffixes (. ; ' "), ?, *, +, standalone | and -, and
    notes in (), [] or {} such as (quietly) or [2x]; a group holding only
    chords, like (Am B7) or the tuplet {Em. Bm'}', is scanned as chords.
    """
    spans, pos = [], 0
    while pos < len(text):
        if text.startswith('[:', pos):
            return None  # a passage sung twice
        end = text.find(GROUPS[text[pos]], pos) if text[pos] in GROUPS else -1
        if end > pos:
            inner = chord_spans(text[pos + 1:end])
            spans += [(pos + 1 + a, pos + 1 + b) for a, b in inner or []]
            pos = end + 1
            continue
        m = CHORD_ITEM.match(text, pos)
        if not m:
            return None
        if m.group('chord'):
            spans.append(m.span('chord'))
        pos = m.end()
    return spans

SUFFIX = re.compile(r"[.;'\"]+")
TUPLET = re.compile(r"\{([^{}]*)\}([.;'\"]*)")
HALF_BEATS = {'.': 4, ';': 6, "'": 2, '"': 1}
REST = re.compile(r"(?<![^\s.;'\"{])-+(?=[.;'\"]*(?![^\s}]))")

def half_beats(suffix):
    """The length of a duration suffix; its marks add up."""
    return sum(HALF_BEATS[c] for c in suffix)

class Item:
    """A chord or rest of a chord line with its duration suffix, if any."""
    def __init__(self, text, a, b, kind):
        self.a, self.b, self.kind = a, b, kind
        m = SUFFIX.match(text, b)
        self.suffix = m.group() if m else ''
        self.end = m.end() if m else b
        self.units = half_beats(self.suffix)
        self.in_tuplet = False

    @property
    def beams(self):
        # 1 beam from 2 beats, 2 from 1 beat, 3 below
        return 0 if not self.units else 1 if self.units >= 4 else 2 if self.units >= 2 else 3

def fit_tuplets(text, items, bar):
    """Scale the items in each {...} so they fill the length after it, keeping
    their ratios; returns the tuplets as (match, items). bar is in half beats."""
    tuplets = []
    for m in TUPLET.finditer(text):
        inside = [item for item in items if m.start() < item.a < m.end(1)]
        if not chord_spans(m.group(1)):
            continue
        total = sum(item.units or bar for item in inside)
        for item in inside:
            item.units = Fraction((item.units or bar) * (half_beats(m.group(2)) or bar), total)
            item.in_tuplet = True
        tuplets.append((m, inside))
    return tuplets

def unknown_chord(text):
    """The odd token of a line that is chords except for chord-like typos, else None."""
    if chord_spans(text) is not None:
        return None
    chords, unknown = 0, []
    for token in GROUP.sub(' ', text).split():
        spans = chord_spans(token)
        if spans is None:
            if not NEAR_CHORD.fullmatch(token):
                return None
            unknown.append(token)
        elif spans:
            chords += 1
    if unknown and (chords or re.search(r'[#\d/]', unknown[0]) or all(map(GERMAN_CHORD.fullmatch, unknown))):
        return unknown[0]
    return None

def above_tab(lines, i):
    # chord names above ASCII tab name the fixed frets below; they are not transposed
    following = next((line for line in lines[i + 1:] if line.strip()), '')
    return bool(TAB_LINE.search(following))

class Section:
    def __init__(self, line_no, label, rest):
        self.line_no = line_no
        self.label = label
        self.rest = rest
        self.lines = []

class Song:
    def __init__(self):
        self.header = {}
        self.sections = []
        self.error: ParseError | None = None
        self.beam_size = 8
        self.warnings = []

    def warn(self, line_no, msg):
        self.warnings.append((line_no, msg))

    def messages(self):
        out = [f'warning: {no}: {msg}' for no, msg in self.warnings]
        if self.error is not None:
            out.append(f'error: {self.error.line_no}: {self.error.msg}')
        return out

def body_lines(song):
    """(section, line number, text, transposable) of each label line rest and body line."""
    tablature = False
    for section in song.sections:
        tablature = tablature or section.label == TABLATURE
        yield section, section.line_no, section.rest, not tablature
        for i, line in enumerate(section.lines):
            plain = tablature or TAB_LINE.search(line) or above_tab(section.lines, i)
            yield section, section.line_no + 1 + i, line, not plain

def check_chords(song):
    for _, no, text, transposable in body_lines(song):
        token = transposable and unknown_chord(text)
        if token:
            song.warn(no, f'chord line not transposed: unknown token "{token}"')
        if transposable and chord_spans(text) and LATE_SUFFIX.search(text):
            song.warn(no, 'write the duration before the "?": "C.?"')

def is_chord_line(text):
    # a lone "-" means no chords play over the lyric line below
    spans = chord_spans(text)
    if spans is None:
        return bool(unknown_chord(text))
    return bool(spans) or bool(re.search(r'(?<!\S)(?:-+|\?)(?!\S)', GROUP.sub(' ', text)))

NO_CHORDS = 'lyric line(s) without a chord line above'
# the section label of that warning (progress.py)
BARE_LYRICS = re.compile(rf'warning: \d+: (\[.*\]): \d+ {re.escape(NO_CHORDS)}')

def check_lyrics(song):
    for section in song.sections:
        if section.label == TABLATURE:
            return
        if is_chord_line(section.rest):
            continue
        missing, prev = [], None
        for i, line in enumerate(section.lines):
            if not line.strip():
                kind = None
            elif TAB_LINE.search(line) or above_tab(section.lines, i):
                kind = 'tab'
            elif is_chord_line(line):
                kind = 'chord'
            elif chord_spans(line) is not None:
                kind = 'note'
            else:
                kind = 'lyric' if prev in ('chord', 'tab') else 'missing'
                if kind == 'missing':
                    missing.append(section.line_no + 1 + i)
            prev = kind
        if missing:
            song.warn(missing[0], f'{section.label}: {len(missing)} {NO_CHORDS}; add the chords, or "-" where no chords play')

def check_indent(song):
    for section, no, text, transposable in body_lines(song):
        if transposable and no != section.line_no and ('\t' in text or re.match(r' {0,3}[^ +]', text) and not is_chord_line(text)):
            song.warn(no, f'indent chord and lyric lines with {INDENT} spaces, not with tabs')
            return

WIDTH = 70  # characters after the indent that a phone held sideways shows at the normal text size

def check_width(song):
    long = [(len(text.rstrip()) - INDENT, no) for section, no, text, transposable in body_lines(song)
            if transposable and no != section.line_no]
    width, no = max(long, default=(0, 0))
    if width > WIDTH:
        song.warn(no, f'the longest line is over {WIDTH} characters, too wide even for a phone held sideways; split long lines at a pause')

def content(lines):
    lines = [line for line in lines if not line.startswith('+')]
    while lines and not lines[-1].strip():
        lines.pop()
    return lines

def check_repeats(song):
    sections = {}
    for section in song.sections:
        name = section.label[1:-1].strip()
        if not name.startswith(REPEAT):
            sections[name] = section
            continue
        target = name[len(REPEAT):].strip()
        if target not in sections:
            song.warn(section.line_no, f'[{name}]: no section [{target}] before this line')
        elif any(TAB_LINE.search(line) for line in sections[target].lines):
            if content(section.lines):
                song.warn(section.line_no, f'[{name}]: [{target}] has ASCII tab, which is not copied; leave only the label (and "+" lines)')
        elif content(section.lines) != content(sections[target].lines):
            song.warn(section.line_no, f'[{name}]: the text differs from [{target}]; repeat it word for word with its chords (extra lines marked "+"), or name the section differently')

def check_line(song, no, line):
    if COUNT_IN_PARENS.search(line):
        song.warn(no, 'write the repeat count as [Nx], not (Nx)')
    if re.match(r' +\+', line):
        song.warn(no, 'write "+" at column 0 in place of the indent: "+   text"')
    elif line.startswith('+') and not line.startswith('+   '):
        song.warn(no, 'put 3 spaces after "+" so the text stays at column 4: "+   text"')

def parse_label(song, no, line):
    end = line.find(']')
    if end < 0:
        raise ParseError(no, 'section label without "]"')
    name = line[1:end].strip()
    if COUNT_IN_LABEL.search(name):
        song.warn(no, 'repeat count inside the label; write it after the label as [Nx]: "[repeat Chorus]  [2x]"')
        name = ' '.join(COUNT_IN_LABEL.sub(' ', name).split())
    song.sections.append(Section(no, line[:end + 1], line[end + 1:]))
    return name

def looks_aligned(rest):
    # chords spread out to sit above lyric syllables
    return (bool(chord_spans(rest))
            and bool(re.match(r' {4}', rest) or re.search(r'\S {4,}\S', rest)))

def parse_body(song, lines, start):
    aligned_at = None
    for no, line in enumerate(lines[start:], start + 1):
        if line.startswith('['):
            name = parse_label(song, no, line)
            check_line(song, no, line)
            aligned_at = no if looks_aligned(song.sections[-1].rest) else None
            if REPEAT_ANY_CASE.match(name) and not name.startswith(REPEAT):
                song.warn(no, 'write "repeat" in lowercase: "[repeat Chorus]"')
            continue
        if not song.sections:
            if line.strip():
                raise ParseError(no, 'text before the first section label')
            continue
        check_line(song, no, line)
        if aligned_at is not None and line.strip():
            if '|' not in line:
                song.warn(aligned_at, 'chords on the label line seem aligned above the first lyric line; put them on their own line (label chords are a pattern for the whole section)')
            aligned_at = None
        song.sections[-1].lines.append(line)
    if song.sections:
        last = song.sections[-1].lines
        while last and not last[-1].strip():
            last.pop()

def parse_header(lines):
    if not lines or lines[0] != '---':
        return 0, {}
    try:
        end = lines.index('---', 1)
    except ValueError:
        raise ParseError(1, 'header has no closing "---"')
    import yaml
    try:
        data = yaml.safe_load('\n'.join(lines[1:end])) or {}
    except yaml.YAMLError as e:
        raise ParseError(1, 'header is not valid YAML: ' + ' '.join(str(e).split()))
    if not isinstance(data, dict):
        raise ParseError(1, 'header is not a YAML mapping')
    return end + 1, data

def parse_song_from_tab(lines):
    song = Song()
    try:
        start, header = parse_header(lines)
        song.header = header
        # a beam group holds one bar
        m = re.match(r'(\d+)/', str(header.get('time', '')))
        if m:
            song.beam_size = 2 * int(m.group(1))
        parse_body(song, lines, start)
        check_chords(song)
        check_lyrics(song)
        check_width(song)
        check_indent(song)
        check_repeats(song)
    except ParseError as e:
        song.error = e
    return song

def split_lines(source):
    lines = [line.rstrip('\r') for line in source.split('\n')]
    if lines[-1] == '':
        lines.pop()
    return lines

UNKNOWN = re.compile(r"(?<![^\s{])\?(?=[.;'\"]*(?![^\s}]))")
TIMES = re.compile(r'\[(\d+)x\]')

def chords_of(text, bar, timed):
    """The chords and rests of a chord line; bar is in half beats, timed: the song has a time signature."""
    spans = chord_spans(text)
    items = []
    if spans is None:
        if not unknown_chord(text):
            return []
        # one odd name must not lose the others
        words = [(m, chord_spans(m.group())) for m in re.finditer(r'\S+', text)]
        spans = [(m.start() + a, m.start() + b) for m, found in words for a, b in found or []]
        items = [Item(text, *m.span(), 'odd') for m, found in words if found is None]
    items += [Item(text, *span, 'chord') for span in spans]
    items += [Item(text, *m.span(), 'rest') for m in REST.finditer(text)]
    items += [Item(text, *m.span(), 'unknown') for m in UNKNOWN.finditer(text)]
    items.sort(key=lambda item: item.a)
    fit_tuplets(text, items, bar)
    out = []
    for item in items:
        beats = Fraction(item.units or bar) / 2 if item.units or timed else None
        name = {'rest': '-', 'unknown': None}.get(item.kind, text[item.a:item.b])
        out.append({'name': name, 'column': item.a,
                    'beats': beats if beats is None else int(beats) if beats.denominator == 1 else round(float(beats), 4),
                    'uncertain': item.kind == 'odd' or item.kind == 'chord' and text[item.end:item.end + 1] == '?'})
    return out

def section_data(section, bar, timed, tablature):
    name = section.label[1:-1].strip()
    repeat = name.startswith(REPEAT)
    times = TIMES.findall(section.rest)
    after = TIMES.split(section.rest)[-1]
    single = len(times) == 1 and not chord_spans(GROUP.sub('', after))
    lines = []
    for i, text in enumerate(section.lines):
        row = {'type': 'text', 'line': section.line_no + 1 + i, 'text': text, 'extra': text.startswith('+')}
        if not text.strip():
            row['type'] = 'blank'
        elif TAB_LINE.search(text):
            row['type'] = 'tab'
        elif not tablature and is_chord_line(text):
            row |= {'type': 'chords', 'chords': chords_of(text, bar, timed)}
        elif not tablature and chord_spans(text) is None:
            row['type'] = 'lyrics'
        lines.append(row)
    return {'line': section.line_no, 'name': name[len(REPEAT):].strip() if repeat else name, 'repeat': repeat,
            'label': section.rest.rstrip(), 'chords': [] if tablature else chords_of(section.rest, bar, timed),
            'times': int(times[0]) if single else None if times else 1, 'lines': lines}

def song_data(song):
    sections, tablature = [], False
    timed = bool(re.match(r'\d+/', str(song.header.get('time', ''))))
    for section in song.sections:
        tablature = tablature or section.label == TABLATURE
        sections.append(section_data(section, song.beam_size, timed, tablature))
    error = song.error and {'line': song.error.line_no, 'message': song.error.msg}
    return {'header': song.header, 'sections': sections,
            'warnings': [{'line': no, 'message': msg} for no, msg in song.warnings], 'error': error}

def parse(text):
    """The song in the text of a .tab file, as a dict (see the top of this file)."""
    return song_data(parse_song_from_tab(split_lines(text)))

def main(argv):
    if len(argv) > 1 or argv[:1] in (['-h'], ['--help']):
        print(__doc__)
        return 0 if len(argv) == 1 else 2
    if argv:
        try:
            with open(argv[0], encoding='utf-8') as file:
                text = file.read()
        except (OSError, UnicodeDecodeError) as e:
            print(f'error: {argv[0]}: {e}', file=sys.stderr)
            return 2
    else:
        text = sys.stdin.read()
    song = parse_song_from_tab(split_lines(text))
    json.dump(song_data(song), sys.stdout, ensure_ascii=False, indent=2, default=str)
    print()
    for message in song.messages():
        print(message, file=sys.stderr)
    return 1 if song.error else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
