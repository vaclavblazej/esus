#!/usr/bin/env python3
"""Build the static website (songs + documentation) into a directory.

Usage: build_site.py [OUT]   (default: _site/ at the repository root)

Needs PyYAML and Markdown (scripts/requirements.txt). The output is a build
artifact deployed by CI and is never committed.
"""

import hashlib
import json
import re
import shutil
import sys
import unicodedata
from html import escape, unescape
from math import ceil
from pathlib import Path
from urllib.parse import quote

import i18n
import markdown
import other_sites
import progress
import schema_docs
import chord_families
import difficulty
import song_header
import yaml
from markdown.extensions.toc import slugify

sys.path.insert(0, str(Path(__file__).resolve().parent / 'code'))
import convert  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPO_URL = 'https://github.com/vaclavblazej/esus'
RAW_URL = 'https://raw.githubusercontent.com/vaclavblazej/esus/main'
SCRIPTS = ROOT / 'scripts'
SONG_SCRIPTS = ('chords.js', 'transpose.js', 'textsize.js', 'beats.js', 'bars.js', 'metronome.js', 'panels.js', 'fit.js')
LIST_SCRIPTS = ('facets.js', 'search.js')
TEMPO_SCRIPTS = ('metronome.js', 'tempo.js')
CHORD_SCRIPTS = ('facets.js', 'chords.js')
ASSETS = ('style.css', 'theme.js', 'notation.js', 'keys.js', 'offline.js', 'suggest.js', 'overlay.js', 'other_sites.js', 'sw.js', 'manifest.webmanifest', 'favicon.svg')
SITE_URL = 'https://vaclavblazej.github.io/esus/'
MARKER = '.build_site'
SONG_CACHE = {}

# slug, folder, string key of the category name (strings.json)
CATEGORIES = [
    ('czech', ROOT / 'songs' / 'czech', 'category.czech'),
    ('english', ROOT / 'songs' / 'english', 'category.english'),
    ('extras-czech', ROOT / 'extras' / 'czech', 'category.extras-czech'),
    ('extras-english', ROOT / 'extras' / 'english', 'category.extras-english'),
    ('melodies', ROOT / 'extras' / 'melodies', 'category.melodies'),
]
# each song is tagged with the folders of its path (extras/czech: extras, czech);
# the search on the home page filters by these tags
SITE_NAME = 'Ešus'
SITE_LOGO = 'Ešus<span class="ext">4</span>'  # only drawn in the top bar
EXTRAS = 'extras'
# folder: (lang attribute of its songs, string key of the search choice)
LANGUAGES = {'czech': ('cs', 'list.czech'), 'english': ('en', 'list.english')}
# how hard the chords are (difficulty.py): string key
LEVELS = {level: f'level.{level}' for level in range(1, 6)}
HIDDEN = ' class="visually-hidden"'
DESCRIPTIONS = {'melodies': 'song.descriptionMelody'}
DOCS = [
    ('tab_format', 'docs.tabFormat', lambda: (ROOT / 'docs' / 'tab_format.md').read_text(encoding='utf-8')),
    ('tab-header', 'docs.header', lambda: schema_docs.generate(schema_docs.load_schema())),
]


def page(title, body, depth, scripts=(), *, title_key=None, song=False, description=None, base='', heading=''):
    """A whole page, with the heading in the top bar if given; title is the text, or title_key its string key. description: (key, args)."""
    up = '../' * depth
    base_tag = f'<base href="{base}">\n' if base else ''
    title_tag = i18n.tag('title', title_key) if title_key else f'<title>{escape(title)}</title>'
    description_tag = ''
    if description:
        key, args = description
        description_tag = f'<meta name="description"{i18n.attrs(args=args, content=key)}>\n'
    # on the pages with the song list, search.js uses the search in the top bar itself
    if scripts != LIST_SCRIPTS:
        scripts = (*scripts, 'overlay.js')
    script_tag = ''.join(f'<script src="{up}{name}" defer></script>\n' for name in scripts)
    # with a song open, its name stands in the place of the site's
    note = ('<svg class="note" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">'
            '<ellipse cx="9" cy="18" rx="4.5" ry="3.5" transform="rotate(-20 9 18)"/>'
            '<path d="M11.5 2h2c.3 3.5 6 4.5 5 11-.8-3-2.8-4.3-5-4.8V18h-2z"/></svg>')
    home = (f'<a class="site-title" href="{up}index.html"{i18n.attrs(title="nav.songs", aria_label="nav.songs")}>{note}</a>' if song
            else f'<a class="site-title" href="{up}index.html">{note}<span>{SITE_LOGO}</span></a>')
    # "/" goes to the page's own search if it has one; on song pages the button opens the field
    shortcut = '' if 'aria-keyshortcuts="/"' in body else ' aria-keyshortcuts="/"'
    search_text = i18n.attrs(placeholder='list.searchPlaceholder', aria_label='list.searchLabel')
    icon = ('<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round"><path d="{}"/></svg>')
    search = (f'<form class="site-search" role="search" action="{up}index.html">'
              f'<input type="search" name="q"{search_text}{"" if song else shortcut} autocomplete="off" spellcheck="false" enterkeyhint="search">'
              f'<button{i18n.attrs(title="nav.search", aria_label="nav.search")}{shortcut if song else ""}>'
              f'{icon.format("M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0zM15 15l6 6")}</button>'
              f'<button type="button" class="search-close"{i18n.attrs(title="nav.searchClose", aria_label="nav.searchClose")} hidden>'
              f'{icon.format("M6 6l12 12M18 6L6 18")}</button></form>')
    body_attr = ' class="song-page"' if song else ''
    return f"""<!doctype html>
<html lang="{i18n.LANGS['en']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
{base_tag}{title_tag}
{description_tag}<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="manifest" href="{up}manifest.webmanifest">
<meta name="theme-color" content="#fbf4e8" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1f1a16" media="(prefers-color-scheme: dark)">
<link rel="stylesheet" href="{up}style.css">
<script src="{up}i18n.js"></script>
<script src="{up}theme.js"></script>
<script src="{up}notation.js"></script>
<script src="{up}keys.js" defer></script>
<script src="{up}offline.js" defer></script>
<script src="{up}suggest.js" defer></script>
{script_tag}</head>
<body{body_attr}>
<header class="bar"><div class="bar-in">
<nav{i18n.attrs(aria_label='nav.label')}>{home}</nav>{heading}
{search}
<nav class="pages"{i18n.attrs(aria_label='nav.pages')}>{i18n.tag('a', 'nav.chords', f' href="{up}chords.html"')}{i18n.tag('a', 'nav.tempo', f' href="{up}tempo.html"')}{i18n.tag('a', 'nav.about', f' href="{up}about.html"')}</nav>
<div class="tools"></div>
</div></header>
{body}
</body>
</html>
"""


def sort_key(name):
    return unicodedata.normalize('NFD', name).encode('ascii', 'ignore').decode().casefold()


def tags(src):
    return src.relative_to(ROOT).parts


def song_state(path):
    """The level (progress.py) of a song that read_song has read."""
    return SONG_CACHE[path][1][4].level


def facet(key, name, options, checked=True, ordered=False):
    """A choice of one option or all: a bar with the name of the field (string key) that chooses all, the options joined below it.
    ordered: an option also chooses those before it."""
    return f"""<fieldset class="choice"{' data-ordered' * ordered}>{i18n.tag('legend', key, HIDDEN)}
<label class="all"><input type="radio" name="{name}" value=""{' checked' * checked}>{i18n.tag('span', key)} {i18n.tag('span', 'list.all')}</label>
<div class="options">
{options}
</div>
</fieldset>"""


def level_options(name, default=None):
    """The options of a facet for how hard the chords are."""
    return '\n'.join(f'<label{i18n.attrs(title=key)}><input type="radio" name="{name}" value="{level}"{" checked" * (level == default)}>'
                     f'<span class="level level-{level}"></span>{i18n.tag("span", key, HIDDEN)}</label>'
                     for level, key in LEVELS.items())


def song_item(href, stem, folders, state, level):
    """A song in the list: its state, language code (a note for melodies), how hard its chords are,
    a plus for extras, name and artist; search.js hides the state and the difficulty when chosen and the code when all songs shown have the same."""
    artist, _, name = stem.rpartition(' - ')
    by = f'<span class="by"><span class="dash"> - </span>{escape(artist)}</span>'
    codes = ''.join(f'<abbr class="lang-code"{i18n.attrs(title=LANGUAGES[tag][1])}>{LANGUAGES[tag][0].upper()}</abbr>'
                    for tag in folders if tag in LANGUAGES) or \
        f'<abbr class="lang-code melody"{i18n.attrs(title="category.melodies")}>♪</abbr>'
    extra = f'<abbr class="extra-mark"{i18n.attrs(title="list.extras")}>+</abbr>' if EXTRAS in folders else '<span class="extra-mark"></span>'
    bars = f'<span class="level level-{level}"{i18n.attrs(title=LEVELS[level])}>{i18n.tag("span", LEVELS[level], HIDDEN)}</span>' if level else '<span class="level"></span>'
    key = f'state.{state}'
    dot = f'<span class="state-dot state-{state}"{i18n.attrs(title=key)}>{i18n.tag("span", key, HIDDEN)}</span>'
    return (f'<li data-tags="{escape(" ".join(folders))}" data-state="{state}" data-level="{level or ""}">{dot}{codes}{bars}{extra}'
            f'<a href="{href}" title="{escape(stem)}"><span class="song-name">{escape(name)}</span>{by if artist else ""}</a></li>')


def faceted_list(songs):
    """All songs with their tags and state, extras in a second list; search.js filters them by the facet
    controls (only done songs at first) and shows the others below them only when few match."""
    everything = sorted(((slug, src, stem) for slug, src, _ in CATEGORIES for stem in songs[slug]),
                        key=lambda s: sort_key(' - '.join(reversed(s[2].rpartition(' - ')[::2]))))

    def lis(extras):
        return '\n'.join(song_item(song_href(slug, stem), stem, tags(src), song_state(src / f'{stem}.tab'),
                                   difficulty.group(SONG_CACHE[src / f'{stem}.tab'][1][1]))
                         for slug, src, stem in everything if (EXTRAS in tags(src)) == extras)
    main = sum(EXTRAS not in tags(src) for _, src, _ in everything)
    present = {tag for _, src, _ in everything for tag in tags(src)}
    languages = '\n'.join(f'<label><input type="radio" name="lang" value="{code}"> {i18n.tag("span", key)}</label>'
                          for code, (_, key) in LANGUAGES.items() if code in present)
    states = '\n'.join(f'<label{i18n.attrs(title=key)}><input type="radio" name="state" value="{state}"{" checked" * (state == progress.LEVELS[-1])}>'
                       f'<span class="state-dot state-{state}"></span>{i18n.tag("span", key, " class=\'visually-hidden\'")}</label>'
                       for state, key in ((level, f'state.{level}') for level in progress.LEVELS))
    return f"""<form class="search" hidden>
<div class="facets">
<label class="toggle"><input type="checkbox" name="{EXTRAS}" data-tag="{EXTRAS}"> <span class="extra-mark" aria-hidden="true">+</span>{i18n.tag('span', 'list.extras')}</label>
{facet('list.language', 'lang', languages)}
{facet('list.state', 'state', states, checked=False)}
{facet('level.heading', 'level', level_options('level'), ordered=True)}
</div>
</form>
<p class="count-line"><span class="count" aria-live="polite">{i18n.tag('span', 'list.count', n=main)}</span> {i18n.tag('button', 'list.showAll', ' type="button" class="show-all" hidden')}</p>
<ul class="songs">
{lis(False)}
</ul>
<hr class="more">
<ul class="songs more"{i18n.attrs(aria_label='list.more')}>
{lis(True)}
</ul>
{i18n.markup('p', 'list.empty', ' class="empty" hidden')}"""


def redirect(title_key, target, depth, text_key='redirect.text'):
    """A page kept so old links work; it sends the reader to the target, mostly the home page with the matching facets."""
    up = '../' * depth
    url = escape(up + target)
    body = f'{i18n.tag("h1", title_key)}\n{i18n.markup("p", text_key, url=up + target)}'
    html = page(None, body, depth, title_key=title_key)
    charset = '<meta charset="utf-8">\n'
    return html.replace(charset, f'{charset}<meta http-equiv="refresh" content="0; url={url}">\n', 1)


def fit_tabs(fragment, lang=None):
    """Mark each tab with the dimensions needed for responsive columns, and the song's language."""
    lang = f' lang="{lang}"' if lang else ''

    def mark(m):
        kind, content = m.groups()
        # without what CSS hides (.ind, .br)
        lines = unescape(re.sub(r'<span class="(?:ind|br)">[^<]*</span>|<[^>]*>', '', content)).splitlines()
        width = max(map(len, lines), default=0)
        sections = content.count('<span class="tab-section')
        columns = max(1, min(sections, ceil(len(lines) / 24)))
        return (f'<pre class="{f"tab {kind}" if kind else "tab"}" tabindex="0" role="region"{i18n.attrs(aria_label="song.tab")}{lang} '
                f'style="--cols:{width};--columns:{columns}">{content}</pre>')
    return re.sub(r'<pre(?: class="(\w+)")?>(.*?)</pre>', mark, fragment, flags=re.DOTALL)


def song_href(slug, stem, prefix=''):
    return f'{prefix}{slug}/{quote(stem)}.html'


def report(name, fragment, lines, counts):
    if any(line.startswith('warning: ') for line in lines):
        counts['songs'] += 1
    for line in lines:
        m = re.match(r'(warning|error): (\d+): (.*)', line)
        if m:
            kind, no, msg = m.groups()
            counts[kind] += 1
            print(f'warning: {name}:{no}: {msg}' + (' (rendered raw)' if kind == 'error' else ''))
    if fragment is None:
        counts['error'] += 1
        print(f'warning: {name}: convert.py failed: {"".join(lines[-1:])}')


def source_links(path):
    rel = quote(path.resolve().relative_to(ROOT).as_posix())
    edit = i18n.tag('a', 'song.edit', f' href="{REPO_URL}/edit/main/{rel}"')
    raw = i18n.tag('a', 'song.raw', f' href="{RAW_URL}/{rel}"')
    return f'<p class="source-links">{edit}{raw}</p>'


def same_as(path, pages):
    if not path.is_symlink():
        return ''
    target = pages.get(path.resolve())
    if target is None:
        return ''
    slug, stem = target
    return i18n.markup('p', 'song.sameAs', ' class="same-as"', href=song_href(slug, stem, '../'), title=stem) + '\n'


def song_heading(stem, attrs):
    """The song name, then the artist (a link to their songs), which gives way when the top bar is narrow."""
    artist, _, name = stem.rpartition(' - ')
    search = i18n.attrs(title='song.byArtist', args={'artist': artist})
    by = f' <a class="artist" href="../index.html?q={quote(artist, safe="")}"{search}>{escape(artist)}</a>' if artist else ''
    return f'\n<h1{attrs}><a class="name" href="{quote(stem)}.html" title="{escape(stem)}">{escape(name)}</a>{by}</h1>'


def read_song(path):
    """(text, HTML fragment or None if convert.py failed, its messages, header data, Progress), kept until the file changes (for preview.py)"""
    source = path.read_bytes()
    known = SONG_CACHE.get(path)
    if known and known[0] == source:
        return known[1]
    text = path.read_text(encoding='utf-8', errors='replace')
    try:
        fragment, messages = convert.convert(source.decode('utf-8'))
    except Exception as e:  # one broken song must not stop the build
        fragment, messages = None, [f'{type(e).__name__}: {e}']
    try:
        data = song_header.front_matter(text)
    except yaml.YAMLError:
        data = {}
    song = text, fragment, messages, data, progress.assess(data, fragment, messages)
    SONG_CACHE[path] = source, song
    return song


def build_songs(out):
    songs = {}
    counts = {'warning': 0, 'error': 0, 'songs': 0}
    for slug, src, _ in CATEGORIES:
        songs[slug] = sorted((p.stem for p in src.glob('*.tab')), key=sort_key)
    pages = {(src / f'{stem}.tab').resolve(): (slug, stem)
             for slug, src, _ in CATEGORIES for stem in songs[slug]
             if not (src / f'{stem}.tab').is_symlink()}
    for slug, src, _ in CATEGORIES:
        (out / slug).mkdir(parents=True)
        lang = next((LANGUAGES[tag][0] for tag in tags(src) if tag in LANGUAGES), None)
        lang_attr = f' lang="{lang}"' if lang else ''
        for stem in songs[slug]:
            path = src / f'{stem}.tab'
            text, fragment, messages, data, how_far = read_song(path)
            report(f'{src.name}/{stem}.tab', fragment, messages, counts)
            header = links = source_links(path)
            if fragment is not None:
                chords = '<span class="chord' in fragment
                fragment, tag, rest = fragment.partition('<pre class="tablature">')
                header = song_header.render(data, how_far, chords=chords, links=links, tablature=fit_tabs(tag + rest, lang))
            else:
                fragment = f'{i18n.tag("p", "song.convertFailed")}\n<pre>\n{escape(text)}</pre>'
            rel = path.resolve().relative_to(ROOT).as_posix()
            key = f' data-key="{escape(str(data["key"]))}"' if 'key' in data else ''
            if isinstance(data.get('tempo'), int):
                key += f' data-tempo="{data["tempo"]}"' + (f' data-time="{escape(str(data["time"]))}"' if 'time' in data else '')
            body = f'''<main data-source="{escape(rel)}"{key}>
{same_as(path, pages)}<div class="song-toolbar">
{header}
</div>
{fit_tabs(fragment, lang)}</main>'''
            description = (DESCRIPTIONS.get(slug, 'song.description'), {'title': stem})
            (out / slug / f'{stem}.html').write_text(
                page(stem, body, 1, SONG_SCRIPTS, song=True, description=description, heading=song_heading(stem, lang_attr)), encoding='utf-8')
    print(f'{counts["error"]} songs rendered raw, {counts["warning"]} warnings in {counts["songs"]} songs')
    return songs


def build_lists(out, songs):
    # the song lists of old links, now home page searches
    for slug, src, label in CATEGORIES:
        query = '&'.join([f'{EXTRAS}=1'] * (EXTRAS in tags(src))
                         + [f'lang={tag}' for tag in tags(src) if tag in LANGUAGES] + ['state=all'])
        (out / slug / 'index.html').write_text(redirect(label, f'index.html?{query}', 1),
                                               encoding='utf-8')
    (out / 'all.html').write_text(redirect('category.all', 'index.html?state=all', 0), encoding='utf-8')
    (out / 'extras').mkdir()
    (out / 'extras' / 'index.html').write_text(redirect('category.extras', f'index.html?{EXTRAS}=1&state=all', 1),
                                               encoding='utf-8')

    all_songs = faceted_list(songs)
    body = f"""<h1 class="visually-hidden">{SITE_NAME}</h1>
{all_songs}
"""
    (out / 'index.html').write_text(
        page(SITE_NAME, body, 0, LIST_SCRIPTS, description=('site.description', None)), encoding='utf-8')

    # GitHub Pages serves this for any missing path, so links resolve against <base>
    body = f"""{i18n.tag('h1', 'notFound.title')}
{i18n.markup('p', 'notFound.text')}
{all_songs}
"""
    (out / '404.html').write_text(page(None, body, 0, LIST_SCRIPTS, title_key='notFound.title', base=SITE_URL),
                                  encoding='utf-8')


def build_tempo(out):
    """tempo.html: tap tempo and a metronome (tempo.js)."""
    def choice(cls, label, items):
        buttons = ''.join(i18n.tag('button', text, f' type="button" value="{value}"') if text else
                          f'<button type="button" value="{value}">{value}</button>' for value, text in items)
        heading = i18n.tag('span', label, ' class="choice-label"')
        return f'<div class="{cls}" role="group"{i18n.attrs(aria_label=label)}>{heading}{buttons}</div>'

    def scale(value, text, key):
        return f'<button type="button" class="tap-scale" value="{value}"{i18n.attrs(aria_label=key, title=key)}>{text}</button>'
    times = choice('time-choice', 'tempo.time', [(t, None) for t in ('2/4', '3/4', '4/4', '5/4', '6/8', '7/8')])
    subs = choice('sub-choice', 'tempo.subdivision', [('1', 'tempo.quarters'), ('2', 'tempo.eighths'),
                                                      ('4', 'tempo.sixteenths'), ('3', 'tempo.triplets')])
    body = f"""{i18n.tag('h1', 'tempo.title')}
{i18n.tag('p', 'tempo.intro', ' class="tempo-intro"')}
<div class="tempo-page" hidden>
<section class="tap"{i18n.attrs(aria_label='tempo.tapHeading')}>
<button type="button" class="tap-pad"><svg class="tap-plot" viewBox="0 0 320 150" aria-hidden="true"></svg>
<span class="tap-bpm">0</span> <span class="tap-unit">BPM <span class="tap-error"></span></span>
<span class="tap-count"></span>
{i18n.tag('span', 'tempo.steady', ' class="tap-steady"')}</button>
<p class="tap-actions">{i18n.tag('button', 'tempo.reset', ' type="button" class="tap-reset"')}{scale('0.5', '½×', 'tempo.half')}{scale('2', '2×', 'tempo.double')}</p>
</section>
<section class="metronome">
{i18n.tag('h2', 'tempo.metronome')}
<p class="bpm-row"><label class="bpm-field"><input type="number" name="bpm" min="20" max="400" inputmode="numeric"{i18n.attrs(aria_label='tempo.bpmLabel')}> <span>BPM</span></label>{i18n.tag('button', 'tempo.start', ' type="button" class="metronome-start" aria-pressed="false"')}</p>
<div class="beat-dots" aria-hidden="true"></div>
{times}
{subs}
</section>
</div>
{i18n.markup('p', 'tempo.credit', ' class="muted"')}
"""
    (out / 'tempo.html').write_text(page(None, body, 0, TEMPO_SCRIPTS, title_key='tempo.title',
                                         description=('tempo.description', None)), encoding='utf-8')


def hold_levels(chords):
    """How hard each hold of each chord is, from chord_difficulty.json: the usual one, then the easier ones."""
    easier = json.loads((SCRIPTS / 'chord_difficulty.json').read_text(encoding='utf-8'))['easier']
    levels = {}
    for chord, holds in chords.items():
        levels[chord] = [difficulty.level(chord)]
        for hold in holds[1:]:
            rating = easier.get(chord)
            if not rating or rating['hold'] != hold.split()[0]:
                raise ValueError(f'chord_difficulty.json: no rating of the easier hold {hold} of {chord}')
            levels[chord].append(rating['level'])
    return levels


def learning_order(chords):
    """When to learn each chord, 1 (first) to 5, from chord_order.json."""
    order = json.loads((SCRIPTS / 'chord_order.json').read_text(encoding='utf-8'))
    if unknown := order['chords'].keys() - set(chords):
        raise ValueError(f'chord_order.json: not in chord_shapes.json: {", ".join(sorted(unknown))}')
    return {c: order['chords'].get(c) or order['types'].get(re.sub('^[A-G][#b]?', '', c), 5) for c in chords}


def build_chords(out):
    """chords.html: diagrams of the chords by learning order, difficulty, root and kind, with a search (chords.js)."""
    search = i18n.attrs(placeholder='diagrams.example', aria_label='diagrams.search')
    root_choices = '\n'.join(f'<label><input type="radio" name="root" value="{name}"><span class="root-name">{name}</span></label>'
                             for name in ('C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B'))
    kind_choices = '\n'.join(f'<label{i18n.attrs(title=f"kind.{kind}Title")}><input type="radio" name="kind" value="{kind}">{i18n.tag("span", f"kind.{kind}")}</label>'
                             for kind in ('major', 'minor', 'seventh', 'sus', 'added', 'dim', 'power'))
    level_choices = level_options('show')
    learn_choices = '\n'.join(f'<label{i18n.attrs(title=f"learn.{n}")}><input type="radio" name="learn" value="{n}"{" checked" * (n == 2)}>'
                              f'<span aria-hidden="true">{n}</span>{i18n.tag("span", f"learn.{n}", HIDDEN)}</label>' for n in range(1, 6))
    body = f"""{i18n.tag('h1', 'diagrams.title')}
<form class="search chord-search" role="search" autocomplete="off" hidden>
<input type="search" name="q"{search} aria-keyshortcuts="/" autocomplete="off" autocapitalize="off" spellcheck="false">
<div class="facets">
{facet('learn.heading', 'learn', learn_choices, checked=False, ordered=True)}
{facet('level.heading', 'show', level_choices, ordered=True)}
{facet('root.heading', 'root', root_choices)}
{facet('kind.heading', 'kind', kind_choices)}
<label class="toggle"{i18n.attrs(title='shape.toggleTitle')}><input type="checkbox" name="shapes"> {i18n.tag('span', 'shape.toggle')}</label>
</div>
</form>
<details>{i18n.tag('summary', 'diagrams.how')}{i18n.tag('p', 'diagrams.intro')}</details>
<div class="chord-sheet"></div>
{i18n.tag('p', 'diagrams.empty', ' class="empty" hidden')}
"""
    (out / 'chords.html').write_text(page(None, body, 0, CHORD_SCRIPTS, title_key='diagrams.title',
                                          description=('diagrams.description', None)), encoding='utf-8')


def build_about(out):
    """What a new visitor should know; the details are closed at first."""
    def rows(items):
        return '\n'.join(f'<tr><td>{" ".join(f"<{tag}>{escape(mark)}</{tag}>" for mark in marks)}</td>{i18n.tag("td", key)}</tr>'
                         for tag, marks, key in items)
    def card(name, link=''):
        button = f"\n<p>{i18n.tag('a', f'about.{name}Link', link)}</p>" if link else ''
        return f"<section>\n{i18n.tag('h2', f'about.{name}')}\n{i18n.markup('p', f'about.{name}Text')}{button}\n</section>"

    marks = rows([('code', ['Am'], 'about.bar'), ('code', ["Am'", 'Am.', 'Am;'], 'about.beats'), ('code', ['Am"'], 'about.half'),
                  ('code', ['-'], 'about.rest'), ('code', ['Am?'], 'about.uncertain'), ('code', ['[: … :]'], 'about.twice'),
                  ('code', ['+'], 'about.extra')])
    symbols = '\n'.join([
        *(f'<tr><td><span class="state-dot state-{level}"></span></td>{i18n.tag("td", f"state.{level}")}</tr>' for level in progress.LEVELS),
        f'<tr><td><span class="level level-1"></span> <span class="level level-5"></span></td>{i18n.tag("td", "about.level")}</tr>',
        f'<tr><td><b>+</b></td>{i18n.tag("td", "about.lesser")}</tr>'])
    keys = rows([('kbd', ['/'], 'about.keySearch'), ('kbd', ['+', '-', '0'], 'about.keyKey'),
                 ('kbd', ['[', ']'], 'about.keySize'), ('kbd', ['m'], 'about.keyTempo')])
    body = f"""<main class="about-page">
{i18n.tag('h1', 'about.title')}
{i18n.tag('p', 'about.intro', ' class="lead"')}
<div class="about-cards">
{card('mistake', f' href="{REPO_URL}/issues/new" class="open-feedback"')}
{card('missing', ' href="docs/new_song.html"')}
{card('reuse')}
{card('rules')}
</div>
<details>{i18n.tag('summary', 'about.marks')}
<table>
{marks}
</table>
</details>
<details>{i18n.tag('summary', 'about.list')}
<table>
{symbols}
</table>
</details>
<details>{i18n.tag('summary', 'about.keys')}
<table>
{keys}
</table>
</details>
<p>{i18n.tag('a', 'docs.otherSites', ' href="docs/other_sites.html"')}</p>
{i18n.markup('p', 'about.developers', repo=REPO_URL)}
</main>"""
    (out / 'about.html').write_text(page(None, body, 0, title_key='about.title',
                                         description=('about.description', None)), encoding='utf-8')


def doc_html(text, prefix=''):
    toc = {'slugify': lambda value, separator: prefix + slugify(value, separator)}
    html = markdown.markdown(text, extensions=['tables', 'fenced_code', 'toc'], extension_configs={'toc': toc})
    return re.sub(r'href="([^":/#]+)\.md(#[^"]*)?"', r'href="\1.html\2"', html)


def write_both(out, name, title_key, texts, scripts=()):
    """A page of docs/ that holds its text in both languages; CSS shows the one chosen."""
    body = '\n'.join(f'<div lang="{lang}" class="only-{lang}">\n{html}\n</div>' for lang, html in texts.items())
    (out / 'docs' / f'{name}.html').write_text(page(None, body, 1, scripts, title_key=title_key), encoding='utf-8')


def build_guide(out):
    """How to write a song."""
    texts = {'en': (ROOT / 'docs' / 'new_song.md').read_text(encoding='utf-8'),
             'cs': (ROOT / 'docs' / 'new_song.cs.md').read_text(encoding='utf-8')}
    parts = [re.findall(r'^```.*?^```$|^#+(?= )', text, re.MULTILINE | re.DOTALL) for text in texts.values()]
    if parts[0] != parts[1]:
        sys.exit('docs/new_song.md and docs/new_song.cs.md must have the same headings and examples')
    write_both(out, 'new_song', 'docs.newSong', {lang: doc_html(text, 'cs-' * (lang == 'cs')) for lang, text in texts.items()})


def build_other_sites(out):
    text = other_sites.PATH.read_text(encoding='utf-8')
    quality = other_sites.QUALITY_PATH.read_text(encoding='utf-8')
    write_both(out, 'other_sites', 'docs.otherSites', {lang: other_sites.generate(text, quality, lang) for lang in i18n.LANGS},
               ('other_sites.js',))


def build_docs(out):
    docs = out / 'docs'
    docs.mkdir()
    shutil.copy(schema_docs.SCHEMA_PATH, docs / schema_docs.SCHEMA_PATH.name)
    build_guide(out)
    build_other_sites(out)
    # the other documents are only in English
    note = i18n.tag('p', 'docs.englishOnly', ' class="lang-note"')
    for name, title, source in DOCS:
        body = f'{note}\n<div lang="en">\n{doc_html(source())}\n</div>'
        (docs / f'{name}.html').write_text(page(None, body, 1, title_key=title), encoding='utf-8')
    (docs / 'index.html').write_text(redirect('about.title', 'about.html', 1, 'redirect.about'), encoding='utf-8')


def write_offline_list(out):
    """offline.json: every page and asset for "Download all", their size in bytes, and a version that changes with the site."""
    skip = {MARKER, 'offline.json', 'sw.js'}
    files = sorted(p for p in out.rglob('*') if p.is_file() and p.name not in skip)
    digest = hashlib.sha256()
    pages = []
    size = 0
    for path in files:
        rel = path.relative_to(out).as_posix()
        digest.update(rel.encode() + b'\0' + path.read_bytes())
        pages.append(quote(rel))
        size += path.stat().st_size
        if path.name == 'index.html':
            # the folder URL serves the same page
            pages.append(quote(rel[:-len('index.html')]) or './')
            size += path.stat().st_size
    data = {'version': digest.hexdigest()[:16], 'size': size, 'pages': pages}
    (out / 'offline.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


def prepare(out):
    if out.exists():
        if not (out / MARKER).exists():
            sys.exit(f'{out} exists and was not created by this script; refusing to overwrite it')
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / MARKER).touch()


def main(argv):
    out = Path(argv[0]).resolve() if argv else ROOT / '_site'
    prepare(out)
    songs = build_songs(out)
    for name in dict.fromkeys(SONG_SCRIPTS + LIST_SCRIPTS + TEMPO_SCRIPTS + CHORD_SCRIPTS + ASSETS):
        shutil.copy(SCRIPTS / name, out / name)
    transpose = (SCRIPTS / 'transpose.js').read_text(encoding='utf-8')
    ratings = json.dumps(json.loads((SCRIPTS / 'chord_difficulty.json').read_text(encoding='utf-8')), ensure_ascii=False)
    (out / 'transpose.js').write_text(transpose.replace('null /* chord_difficulty.json */', ratings), encoding='utf-8')
    chords = (SCRIPTS / 'chords.js').read_text(encoding='utf-8')
    shapes = json.loads((SCRIPTS / 'chord_shapes.json').read_text(encoding='utf-8'))
    shapes['levels'] = hold_levels(shapes['chords'])
    shapes['order'] = learning_order(shapes['chords'])
    shapes |= chord_families.families(shapes['chords'], shapes['levels'], shapes.pop('others'))
    shapes = json.dumps(shapes, ensure_ascii=False)
    (out / 'chords.js').write_text(chords.replace('null /* chord_shapes.json */', shapes), encoding='utf-8')
    (out / 'i18n.js').write_text(i18n.script((SCRIPTS / 'i18n.js').read_text(encoding='utf-8')), encoding='utf-8')
    build_lists(out, songs)
    build_chords(out)
    build_tempo(out)
    build_about(out)
    build_docs(out)
    write_offline_list(out)
    print(f'built {sum(map(len, songs.values()))} songs and {len(DOCS) + 2} docs into {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
