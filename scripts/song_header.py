"""Render the YAML header of a .tab file as the block on top of its song page.

A playing value is "unchecked" until status.checked names its field; that, the
level, the rank and what is left come from progress.py. Labels and the fixed values of the schema are
translated (i18n.py); free text, such as notes, stays as written.
"""

import re
from html import escape
from urllib.parse import quote, urlsplit

import i18n
import yaml
from progress import MAX_RANK

PLAYING = ('capo', 'pitch', 'tuning', 'key', 'time', 'tempo')
# highlighted, hidden when 0
SHIFTS = ('capo', 'pitch')
SKIP = ('title', 'artist', 'status') + PLAYING
# shown under How to play; the rest goes to Info
HOW = ('notes',)
PLAIN = ('type', 'setting', 'release', 'content', 'note')


def front_matter(text):
    lines = [line.rstrip('\r') for line in text.split('\n')]
    if not lines or lines[0] != '---' or '---' not in lines[1:]:
        return {}
    data = yaml.safe_load('\n'.join(lines[1:lines.index('---', 1)]))
    return data if isinstance(data, dict) else {}


def text(value):
    return ', '.join(map(str, value)) if isinstance(value, list) else str(value)


def translated(key, value):
    """The value as HTML, each item translated when the schema fixes it (value.KEY.VALUE)."""
    def one(v):
        k = f'value.{key}.{v}'
        return i18n.tag('span', k) if i18n.has(k) else escape(str(v))
    return ', '.join(map(one, value)) if isinstance(value, list) else one(value)


def badge(level):
    return i18n.tag('span', f'state.{level}', f' class="badge state-{level}"')


def left(progress):
    """What is left to do: found by the scripts, then written in status."""
    items = [i18n.tag('li', key, **args) for key, args in progress.todo]
    items += [f'<li>{i18n.tag("span", "todo.missing")} <span lang="en">{escape(m)}</span></li>' for m in progress.missing]
    items += [f'<li lang="en">{escape(n)}</li>' for n in progress.notes]
    return [f'<details>{i18n.tag("summary", "todo.heading")}<ul class="todo">{"".join(items)}</ul></details>'] if items else []


def link(url):
    url = str(url)
    try:
        host = urlsplit(url).hostname
    except ValueError:
        host = None
    if not url.startswith(('http://', 'https://')) or not host:
        return escape(url)
    return f'<a href="{escape(url)}">{escape(host.removeprefix("www."))}</a>'


def entry(item):
    if not isinstance(item, dict):
        return escape(text(item))
    parts = []
    for key, value in item.items():
        if key == 'url':
            continue
        if key in PLAIN:
            parts.append(translated(key, value))
        elif key == 'author':
            parts.append(i18n.tag('span', 'entry.author', v=text(value)))
        else:
            label = i18n.tag('span', f'entry.{key}') if i18n.has(f'entry.{key}') else escape(str(key))
            parts.append(f'{label} {translated(key, value)}')
    details = ', '.join(parts)
    if 'url' not in item:
        return details
    return link(item['url']) + (f' <span class="muted">{details}</span>' if details else '')


def value_html(value):
    if not isinstance(value, list):
        return escape(text(value))
    items = [entry(item) for item in value]
    if len(items) == 1:
        return items[0]
    return '<ul>' + ''.join(f'<li>{i}</li>' for i in items) + '</ul>'


def playing_value(key, value):
    """The value as HTML."""
    if key == 'pitch' and isinstance(value, int) and value > 0:
        return f'+{value}'
    if key == 'tempo' and isinstance(value, int):
        return i18n.tag('span', 'song.bpm', v=value)
    return translated(key, value)


KEY_CLASS = ' class="key"'


def render(data, progress, chords=False, links='', tablature=''):
    """progress: from progress.py. chords: the tab has chords; chords.js draws them and bars.js their beats, when time is known.
    links: HTML put at the end of Info. tablature: HTML of the [Tablature] block, for How to play."""
    unchecked = progress.unchecked

    def mark(key):
        return ' ' + i18n.tag('span', 'song.unchecked', ' class="unchecked"') if key in unchecked else ''

    def label(key):
        k = f'field.{key}'
        return i18n.tag('dt', k) if i18n.has(k) else f'<dt>{escape(str(key).capitalize())}</dt>'

    out = ['<div class="song-head">']
    play = []
    for k in PLAYING:
        if k in data and not (k in SHIFTS and data[k] == 0):
            classes = 'field' + (' is-unchecked' if k in unchecked else '') + (' is-shifted' if k in SHIFTS else '')
            play.append(f'<span class="{classes}" data-field="{k}">'
                        + f'<span class="field-title">{i18n.tag("span", f"play.{k}", KEY_CLASS)}{mark(k)}</span>'
                        + f' <b>{playing_value(k, data[k])}</b></span>')
        elif k == 'tempo' and k not in data:
            query = f'?time={quote(str(data["time"]))}' if 'time' in data else ''
            play.append(f'<span class="field"><span class="field-title">{i18n.tag("span", "play.tempo", KEY_CLASS)}</span> '
                        + i18n.tag('a', 'play.tapTempo', f' class="tap-tempo" href="../tempo.html{query}"') + '</span>')
        if k == 'key' and chords:
            play.append('<div class="transpose"></div>')  # filled by transpose.js

    def about(keys):
        rows = [f'{label(k)}<dd>{value_html(data[k])}</dd>' for k in keys]
        return ['<dl class="about">\n' + '\n'.join(rows) + '\n</dl>'] if rows else []

    how = ['<div class="song-chords chord-sheet"></div>'] if chords else []
    beats = re.match(r'\d+', str(data.get('time', '')))
    if chords and beats:
        how.append(f'<div class="song-bars" data-beats="{beats.group()}"></div>')
    if tablature:
        how.append(tablature)
    how += about([k for k in HOW if k in data])
    rank = i18n.tag('span', 'song.rank', ' class="muted"', v=progress.rank, max=MAX_RANK)
    info = [f'<p class="progress">{badge(progress.level)} {rank}</p>', *left(progress)]
    info += about([k for k in data if k not in SKIP + HOW])
    info.append(links)

    # panels.js opens the panels with the buttons
    dot = f'<span class="state-dot state-{progress.level}"><span class="visually-hidden">{badge(progress.level)}</span></span>'
    if progress.level == 'draft':
        dot = i18n.tag('span', 'state.draft', ' class="muted"') + '<span class="state-dot state-draft"></span>'
    panels = [('how', how, ''), ('info', info, dot)]
    buttons = ''.join(f'<button type="button" aria-expanded="false" aria-controls="song-{name}">'
                      f'{i18n.tag("span", f"song.{name}")}{extra}</button>' for name, content, extra in panels if content)
    play.append(f'<div class="song-buttons">{buttons}</div>')
    out.append('<div class="play">' + '\n'.join(play) + '</div>')
    for name, content, _ in panels:
        if content:
            out += [f'<div class="song-panel" id="song-{name}" hidden>', *content, '</div>']
    out.append('</div>')
    return '\n'.join(out)
