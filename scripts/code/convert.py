#!/usr/bin/env python3

# Convert a .tab (stdin) to an HTML fragment of its body; tab_parser.py reads the file.

import re
import sys
from html import escape
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import i18n  # noqa: E402
from tab_parser import (  # noqa: E402
    above_tab,
    BARE_LYRICS,  # noqa: F401 (progress.py)
    body_lines,
    chord_spans,
    fit_tuplets,
    INDENT,
    is_chord_line,
    Item,
    parse_song_from_tab,
    REPEAT,
    REST,
    SKIPPED_CHORD,
    split_lines,
    TAB_LINE,
    TABLATURE,
)

def beam_groups(text, items, size=4):
    """Split the beamed items into groups like beamed notes: neighbours with only
    spaces between them, up to size half beats (one bar) in total."""
    groups, group, total = [], [], 0
    for item in items:
        joins = (group and item.units and total + item.units <= size
                 and not text[group[-1].end:item.a].strip())
        if not joins:
            if group:
                groups.append(group)
            group, total = [], 0
        if item.units:
            group.append(item)
            total += item.units
            if total == size:
                groups.append(group)
                group, total = [], 0
    if group:
        groups.append(group)
    return groups

def mark_chords(text, beam_size=8):
    """Escaped text of a chord line: chord names in <span class="chord">, rests
    ("-") in <span class="rest">, duration suffixes in <span class="dur">,
    the braces of a tuplet and the suffix after them in <span class="tuplet">,
    and beams (data-beams) on the chords and rests with a duration and on the
    <span class="gap"> after each, which holds its suffix and joins it to the
    next one in the beam group. Those in a tuplet have their length in half
    beats in data-length."""
    spans = chord_spans(text)
    if spans is None:
        return escape(text)
    items = [Item(text, a, b, 'chord') for a, b in spans]
    items += [Item(text, *m.span(1), 'skipped-chord') for m in SKIPPED_CHORD.finditer(text)]
    items += [Item(text, m.start(), m.end(), 'rest') for m in REST.finditer(text)]
    items.sort(key=lambda item: item.a)
    tuplets = fit_tuplets(text, items, beam_size)
    groups = beam_groups(text, [item for item in items if not item.in_tuplet], beam_size)
    for _, inside in tuplets:
        groups += beam_groups(text, inside, float('inf'))
    braces = {}
    for m, _ in tuplets:
        braces[m.start()] = m.start() + 1
        braces[m.end(1)] = m.end()

    def between(a, b):
        parts = []
        for start in sorted(braces):
            if a <= start < b:
                parts += [escape(text[a:start]), f'<span class="tuplet">{escape(text[start:braces[start]])}</span>']
                a = braces[start]
        return ''.join(parts) + escape(text[a:b])

    following, first, last = {}, set(), {}
    for group in groups:
        for item, nxt in zip(group, group[1:]):
            following[id(item)] = nxt
        first.add(id(group[0]))
        # a lone 3 or 1½ beats gets a beam and a dot, like a dotted note
        last[id(group[-1])] = ' be dot' if len(group) == 1 and group[0].units in (3, 6) else ' be'
    out, pos = [], 0
    for item in items:
        beams = f' data-beams="{item.beams}"' if item.units else ''
        start = ' bs' if id(item) in first else ''
        dur = f'<span class="dur">{escape(item.suffix)}</span>' if item.suffix else ''
        length = f' data-length="{item.units}"' if item.in_tuplet else ''
        nxt = following.get(id(item))
        if item.units and not nxt and not dur:
            start += last[id(item)]
        out += [between(pos, item.a),
                f'<span class="{item.kind}{start}"{beams}{length}>', escape(text[item.a:item.b]), '</span>']
        if nxt:
            out += [f'<span class="gap" data-beams="{min(item.beams, nxt.beams)}">', dur,
                    escape(text[item.end:nxt.a]), '</span>']
            pos = nxt.a
        elif item.units and dur:
            out += [f'<span class="gap{last[id(item)]}"{beams}>', dur, '</span>']
            pos = item.end
        else:
            out.append(dur)
            pos = item.end
    out.append(between(pos, len(text)))
    return ''.join(out)

def print_parse_error(song, lines):
    html_string = []
    html_string.append(i18n.tag('p', 'song.parseError', line=song.error.line_no, msg=song.error.msg))
    html_string.append('<pre>')
    html_string.append(escape('\n'.join(lines)))
    html_string.append('</pre>')
    return '\n'.join(html_string)

STAFF_PART = re.compile(r'(-+)|(\|)')

def staff_line(text, edge):
    """ASCII tab line with its dashes drawn as a staff line and its bars as bar lines."""
    def part(m):
        if m.group(1):
            return f'<span class="st">{m.group(1)}</span>'
        a, b = m.start(), m.end()
        joins = (' l' if text[a - 1:a] == '-' else '') + (' r' if text[b:b + 1] == '-' else '')
        return f'<span class="bl{edge}{joins}">|</span>'
    out, pos = [], 0
    for m in STAFF_PART.finditer(text):
        out += [escape(text[pos:m.start()]), part(m)]
        pos = m.end()
    out.append(escape(text[pos:]))
    return ''.join(out)

# the kinds of sections with a color of their own; the first that matches counts
KINDS = [(kind, re.compile(rf'(?<!pre[ -])(?<!post[ -]){kind}', re.IGNORECASE)) for kind in ('chorus', 'verse')]
# the standard section names, which the site translates; a number may follow
STANDARD_NAMES = {i18n.text(key).lower(): key for key in i18n.STRINGS if key.startswith('section.')}
# styles in the parentheses after a label, e.g. "(female, quiet)", which the site translates
STYLES = {i18n.text(key).lower(): key for key in i18n.STRINGS if key.startswith('style.')}
STYLE_NOTE = re.compile(r'\(([^()<>]+)\)')
TIMES = re.compile(r'\[(\d+)x\]')

def name_html(name):
    """The section name; the part to translate keeps the text of the file in data-written, for suggest.js."""
    word, number = re.fullmatch(r'(.*?)((?: \d+)?)', name).groups()
    key = STANDARD_NAMES.get(word.lower().replace('pre ', 'pre-'))
    return i18n.tag('span', key, f' data-written="{escape(word)}"') + number if key else escape(name)

def style_html(m):
    """A note after the label, translated if all of it is known styles; its punctuation is hidden by CSS (.br)."""
    parts = re.split(r'(\s*,\s*)', m.group(1))
    keys = [STYLES.get(part.strip().lower()) for part in parts[::2]]
    if None in keys:
        return m.group()
    out = [i18n.tag('span', key, f' class="style" data-written="{part}"') for key, part in zip(keys, parts[::2])]
    for i, comma in enumerate(parts[1::2]):
        out[i] += f'<span class="br">{comma}</span>'
    return f'<span class="br">(</span>{"".join(out)}<span class="br">)</span>'

def label_html(label):
    """The section label as a heading: its brackets and "repeat" are hidden by CSS (.br), a repeat gets a sign."""
    name = label[1:-1]
    repeat = name.startswith(REPEAT)
    start = '[' + REPEAT * repeat
    attrs = f' class="again"{i18n.attrs(title="song.repeat")}' if repeat else ''
    return f'<b role="heading" aria-level="2"{attrs}><span class="br">{start}</span>{name_html(name[len(start) - 1:])}<span class="br">]</span></b>'

def common_indent(section):
    """(how much of the indent to hide in the section, the indexes of its lines that have it):
    all but the lines next to ASCII tab, whose columns count from the edge."""
    if section.label == TABLATURE:
        return 0, set()
    inside = set()
    for blank, block in groupby(range(len(section.lines)), key=lambda i: not section.lines[i].strip()):
        block = list(block)
        if not blank and not any(TAB_LINE.search(section.lines[i]) for i in block):
            inside.update(i for i in block if not above_tab(section.lines, i))
    indents = [len(m.group()) for m in (re.match(r'\+? *', section.lines[i]) for i in inside)]
    return min([INDENT, *indents]), inside

def song_to_html(song, lines):
    if song.error:
        return print_parse_error(song, lines)
    parts = ['<pre>']
    tablature = False
    for section, rows in groupby(body_lines(song), key=lambda row: row[0]):
        if section.label == TABLATURE and section is not song.sections[0]:
            # a block of its own, which build_site.py puts under How to play
            parts.append('</pre>\n<pre class="tablature">')
        kind = next((f' {kind}' for kind, name in KINDS if name.search(section.label)), '')
        after = next((n for n, line in enumerate(reversed(section.lines)) if line.strip()), len(section.lines))
        parts.append(f'<span class="tab-section{kind}" data-line="{section.line_no}" style="--after:{after}">')
        tablature = tablature or section.label == TABLATURE
        hide, indented = (0, set()) if tablature else common_indent(section)
        rows = list(rows)
        staff = [no != section.line_no and bool(TAB_LINE.search(text)) for _, no, text, _ in rows]
        for i, (_, no, text, transposable) in enumerate(rows):
            indent = ''
            if hide and i - 1 in indented:
                # stays in the text, so its lines are those of the file
                extra = '<span class="plus"></span>' if text[0] == '+' else ''
                indent = f'<span class="ind">{text[:hide]}</span>{extra}'
                text = text[hide:]
            if staff[i]:
                top = i == 0 or not staff[i - 1]
                bottom = i == len(rows) - 1 or not staff[i + 1]
                edge = ' top bottom' if top and bottom else ' top' if top else ' bottom' if bottom else ''
                line = staff_line(text, edge)
            elif transposable and no != section.line_no and text.strip() and chord_spans(text) is not None:
                below = rows[i + 1][2] if i + 1 < len(rows) else ''
                lyric = below.strip() and not staff[i + 1] and chord_spans(below) is None
                line = f'<span class="above{" lyric" if lyric else ""}">{indent}{mark_chords(text, song.beam_size)}</span>'
            else:
                line = indent + (mark_chords(text, song.beam_size) if transposable else escape(text))
            if not staff[i]:
                line = TIMES.sub(r'<span class="times" data-times="\1">\g<0></span>', line)
            if no == section.line_no:
                line = label_html(section.label) + STYLE_NOTE.sub(style_html, line)
            if transposable and no != section.line_no and is_chord_line(text):
                # with its line break, so the whole line can be hidden
                parts.append(f'<span class="chord-line">{line}\n</span>')
            else:
                parts.append(line + '\n')
        parts.append('</span>')
    parts.append('</pre>')
    return ''.join(parts)

def convert(source):
    """(HTML fragment, warning and error lines) of the text of a .tab file"""
    lines = split_lines(source)
    song = parse_song_from_tab(lines)
    return song_to_html(song, lines) + '\n', song.messages()

def main():
    html, messages = convert(sys.stdin.read())
    print(html, end='')
    for message in messages:
        print(message, file=sys.stderr)

if __name__ == '__main__':
    main()
    sys.exit()
